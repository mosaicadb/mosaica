// Serves NemoANN's SSD index (github.com/GyuyeongKim/NemoANN-public, a modified PipeANN) for bench/, one query at a
// time over a pipe, as diskann_bench.cpp serves DiskANN's. install/nemoann.sh builds it against the library.
//
//   nemoann_bench pq PREFIX DATA.bin BYTES
//       writes PQ codes of BYTES a vector (pivots and codes) for the index at PREFIX from DATA.bin (DiskANN's f32
//       format), with the library's own PQ build, so that one graph serves several memory budgets (and DiskANN's
//       graph, whose disk layout NemoANN reads as it is, can be shared).
//   nemoann_bench nbrstore PREFIX R_MAX
//       builds the in-memory neighbour store (the first R_MAX neighbours of every node, read once from the disk index)
//       and saves it as PREFIX_nbr_store_R<R_MAX>.bin, so that a capped process only loads it.
//   nemoann_bench serve PREFIX QUERIES.npy LABELS.spmat R_MAX MEM_L
//       loads the index: the 32-byte (or other) PQ codes, the in-memory navigation graph PREFIX_mem.index (MEM_L > 0),
//       the rows' labels (LABELS.spmat, a set of labels per row; a row passes a query naming label l when it has l)
//       and the neighbour store (R_MAX). The graph and the full vectors stay on disk, read with io_uring (O_DIRECT),
//       one ring per search thread with a kernel polling thread (SQPOLL; NEMO_SQPOLL_CPU pins it,
//       install/nemoann.patch).
//       Then reads commands on stdin, one per line:
//         q QI K L W LABEL    the K nearest to query QI (QUERIES.npy holds f64 rows), search list L, beam width W,
//                             among the rows with label LABEL (-1: every row, PipeANN's pipelined search unfiltered;
//                             else NemoANN's filter check before each read and graph tunneling)
//         m                   the memory held: VmRSS and RssAnon (kB) after each stage of the load, and the sizes
//                             (bytes) of the parts, as f64s (see `mem` below)
//       and answers q with the search time in ms (f64), the id count (i64), the ids (i64), then six f64 from the
//       search's QueryStats: SSD reads (n_ios), the bytes they read (n_ios x the read size), nodes tunnelled through,
//       PQ distance computations (n_cmps), the time polling I/O and tunnelling (us).
// One search thread; the time is the pipe_search call's own, as acorn_bench and diskann_bench time theirs.
#include <omp.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <sstream>
#include <string>
#include <sys/time.h>
#include <unistd.h>
#include <vector>

#include "linux_aligned_file_reader.h"
#include "ssd_index.h"
#include "utils.h"

static double now_ms() {
    timeval t;
    gettimeofday(&t, nullptr);
    return t.tv_sec * 1e3 + t.tv_usec * 1e-3;
}

// VmRSS or RssAnon of this process, in kB
static double status_kb(const char* field) {
    std::ifstream f("/proc/self/status");
    std::string line;
    size_t n = strlen(field);
    while (std::getline(f, line))
        if (line.compare(0, n, field) == 0 && line[n] == ':') return std::stod(line.substr(n + 1));
    return 0;
}

// f64 rows of a little-endian .npy file, as f32
static std::vector<float> npy_f64_rows(const char* path, size_t& rows, size_t& cols) {
    std::ifstream f(path, std::ios::binary);
    char magic[8];
    f.read(magic, 8);
    if (std::memcmp(magic, "\x93NUMPY", 6) != 0) throw std::runtime_error(std::string(path) + " is not a .npy file");
    size_t hl;
    if (magic[6] == 1) {
        uint16_t h;
        f.read((char*)&h, 2);
        hl = h;
    } else {
        uint32_t h;
        f.read((char*)&h, 4);
        hl = h;
    }
    std::string h(hl, ' ');
    f.read(&h[0], hl);
    if (h.find("'<f8'") == std::string::npos) throw std::runtime_error("queries must be f64");
    auto s = h.find('(', h.find("'shape'")) + 1, e = h.find(')', s);
    std::stringstream ss(h.substr(s, e - s));
    std::string tok;
    std::vector<size_t> shape;
    while (std::getline(ss, tok, ','))
        if (tok.find_first_not_of(' ') != std::string::npos) shape.push_back(std::stoull(tok));
    rows = shape[0];
    cols = shape[1];
    std::vector<double> d(rows * cols);
    f.read((char*)d.data(), d.size() * 8);
    return std::vector<float>(d.begin(), d.end());
}

static std::unique_ptr<pipeann::SSDIndex<float>> open_index(const std::string& prefix,
                                                            std::shared_ptr<AlignedFileReader>& reader) {
    std::unique_ptr<pipeann::SSDIndex<float>> ix(new pipeann::SSDIndex<float>(
        pipeann::Metric::L2, reader, pipeann::get_nbr_handler<float>(pipeann::Metric::L2, "pq"), true));
    if (ix->load(prefix.c_str(), 1) != 0) throw std::runtime_error("cannot load the index " + prefix);
    return ix;
}

static uint64_t file_bytes(const std::string& p) {
    std::ifstream f(p, std::ios::binary | std::ios::ate);
    return f ? (uint64_t)f.tellg() : 0;
}

int main(int argc, char** argv) {
    std::string cmd = argc > 1 ? argv[1] : "";
    if (cmd == "pq" && argc == 5) {
        // PQ codes alone (PREFIX_pq_pivots.bin, PREFIX_pq_compressed.bin) at BYTES a vector, for a graph built
        // elsewhere (DiskANN's, or another budget's): the library's own PQ build, as build_disk_index runs it
        std::string prefix = argv[2];
        std::remove((prefix + "_pq_pivots.bin").c_str());  // the codes are rewritten whole, never reused
        std::remove((prefix + "_pq_compressed.bin").c_str());
        pipeann::get_nbr_handler<float>(pipeann::Metric::L2, "pq")->build(prefix, argv[3], std::atoi(argv[4]));
        return 0;
    }
    if (cmd == "nbrstore" && argc == 4) {
        std::shared_ptr<AlignedFileReader> reader(new LinuxAlignedFileReader());
        auto ix = open_index(argv[2], reader);
        ix->load_nbr_store(std::atoi(argv[3]));
        return 0;
    }
    if (cmd == "serve" && argc == 7) {
        // the answers go to the original stdout; everything the library prints goes to stderr
        FILE* out = fdopen(dup(1), "wb");
        dup2(2, 1);
        std::string prefix = argv[2];
        uint32_t r_max = std::atoi(argv[5]), mem_L = std::atoi(argv[6]);
        size_t nq, d;
        auto q = npy_f64_rows(argv[3], nq, d);
        omp_set_num_threads(1);
        // mem: the stages' VmRSS and RssAnon (kB): start, after the PQ codes and index metadata, after the navigation
        // graph, after the labels, after the neighbour store; then the parts' sizes in bytes: PQ codes file, navigation
        // graph file, labels file, neighbour store file, disk index file
        std::vector<double> mem;
        auto stage = [&]() {
            mem.push_back(status_kb("VmRSS"));
            mem.push_back(status_kb("RssAnon"));
        };
        stage();
        std::shared_ptr<AlignedFileReader> reader(new LinuxAlignedFileReader());
        auto ix = open_index(prefix, reader);
        stage();
        if (mem_L) ix->load_mem_index(prefix + "_mem.index");
        stage();
        ix->load_spmat_filter_store(argv[4]);
        stage();
        ix->load_nbr_store(r_max);
        ix->enable_tunneling();
        stage();
        std::string store = prefix + "_nbr_store_R" + std::to_string(r_max) + ".bin";
        for (auto p : {prefix + "_pq_compressed.bin", prefix + "_mem.index", std::string(argv[4]), store,
                       prefix + "_disk.index"})
            mem.push_back((double)file_bytes(p));
        const auto& meta = ix->meta_;
        double io_bytes = meta.nnodes_per_sector > 0 ? 4096.0 : (double)ROUND_UP(meta.max_node_len, 4096);
        size_t ad = ROUND_UP(meta.data_dim, 8);
        float* qbuf;
        if (posix_memalign((void**)&qbuf, 32, ad * sizeof(float)) != 0) throw std::runtime_error("no memory");
        fprintf(stderr, "nemoann: loaded %s, %zu queries of %zu dimensions (index %lu), read size %.0f\n",
                prefix.c_str(), nq, d, (unsigned long)meta.data_dim, io_bytes);
        if (d != meta.data_dim) throw std::runtime_error("the queries' dimension differs from the index's");
        std::string line;
        while (std::getline(std::cin, line)) {
            std::stringstream ss(line);
            std::string op;
            ss >> op;
            if (op == "m") {
                int64_t n = mem.size();
                fwrite(&n, 8, 1, out);
                fwrite(mem.data(), 8, n, out);
                fflush(out);
                continue;
            }
            if (op != "q") continue;
            size_t qi, k, L, W;
            long label;
            ss >> qi >> k >> L >> W >> label;
            std::memset(qbuf, 0, ad * sizeof(float));
            std::memcpy(qbuf, q.data() + qi * d, d * sizeof(float));
            uint32_t want[2] = {1, (uint32_t)(label < 0 ? 0 : label)};
            const void* filt = label < 0 ? nullptr : (const void*)want;
            std::vector<uint32_t> ids(k);
            pipeann::QueryStats st;
            double s = now_ms();
            size_t got = ix->pipe_search(qbuf, k, mem_L, L, ids.data(), nullptr, W, &st, nullptr, filt);
            double ms = now_ms() - s;
            std::vector<int64_t> res(ids.begin(), ids.begin() + got);
            int64_t n = res.size();
            fwrite(&ms, 8, 1, out);
            fwrite(&n, 8, 1, out);
            fwrite(res.data(), 8, n, out);
            double qs[6] = {st.n_ios, st.n_ios * io_bytes, st.n_tunnels, st.n_cmps, st.bd_io_us, st.bd_tunnel_us};
            fwrite(qs, 8, 6, out);
            fflush(out);
        }
        return 0;
    }
    fprintf(stderr, "usage: nemoann_bench pq PREFIX DATA.bin BYTES | nbrstore PREFIX R_MAX | "
                    "serve PREFIX QUERIES.npy LABELS.spmat R_MAX MEM_L\n");
    return 2;
}
