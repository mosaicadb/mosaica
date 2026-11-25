// anchors-tool FITDIR: the default support-table anchors (Anchors::default, the fit's default seed) written into a fit
// directory, as `vexact --v2 --index DIR --rebuild --anchors N` would, without encoding an index.
fn main() {
    let dir = std::env::args().nth(1).expect("anchors-tool FITDIR");
    let a = vexact::v2::Anchors::default();
    let seed = vexact::fit::FitOptions::default().seed;
    match vexact::fit::write_anchors(&dir, a.image, a.text.as_deref(), a.text_count, seed) {
        Ok(s) => println!("{s}"),
        Err(e) => { eprintln!("{e}"); std::process::exit(1) }
    }
}
