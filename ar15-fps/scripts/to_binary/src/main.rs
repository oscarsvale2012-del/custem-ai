//! Turns the text place into the binary one:  cargo run --release -- in.rbxlx out.rbxl      (with one name: only counts what is in the file)
use rbx_dom_weak::WeakDom;
use std::{collections::BTreeMap, env, fs::File, io::BufReader, io::BufWriter};

fn read(path: &str) -> WeakDom {
    let file = BufReader::new(File::open(path).expect(path));
    if path.ends_with('x') { rbx_xml::from_reader_default(file).expect(path) } else { rbx_binary::from_reader(file).expect(path) }
}

fn count(dom: &WeakDom) -> BTreeMap<String, usize> {
    let mut n = BTreeMap::new();
    for i in dom.descendants() { *n.entry(format!("{} {}", i.class, i.name)).or_insert(0) += 1; }
    n
}

fn main() {
    let a: Vec<String> = env::args().skip(1).collect();
    let dom = read(&a[0]);
    if let Some(out) = a.get(1) {
        rbx_binary::to_writer(BufWriter::new(File::create(out).unwrap()), &dom, dom.root().children()).unwrap();
        assert_eq!(count(&dom), count(&read(out)), "the two files differ");
    }
    println!("{} things", count(&dom).values().sum::<usize>());
}
