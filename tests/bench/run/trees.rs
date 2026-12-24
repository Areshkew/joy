struct Node { left: Option<Box<Node>>, right: Option<Box<Node>> }

fn grow(depth: i64) -> Box<Node> {
    if depth == 0 { return Box::new(Node { left: None, right: None }); }
    Box::new(Node { left: Some(grow(depth - 1)), right: Some(grow(depth - 1)) })
}

fn count(t: &Node) -> i64 {
    match (&t.left, &t.right) {
        (Some(l), Some(r)) => 1 + count(l) + count(r),
        _ => 1,
    }
}

fn main() {
    let n: i64 = std::env::args().nth(1).map_or(8, |s| s.parse().unwrap());
    let old = grow(n);
    let mut all = 0;
    let mut depth = 4;
    while depth <= n {
        for _ in 0..1i64 << (n - depth + 4) { all += count(&grow(depth)); }
        depth += 2;
    }
    println!("{} {}", all, count(&old));
}
