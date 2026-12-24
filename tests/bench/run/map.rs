#[derive(Clone, Copy)]
struct Entry { key: u64, value: u64 }
struct Map { entries: Vec<Entry>, mask: usize, shift: u32, count: i64 }

impl Map {
    // The place of key, or the free one where it belongs. A key of 0 is a free place.
    fn find(&self, key: u64) -> usize {
        let mut i = (key.wrapping_mul(0x9E3779B97F4A7C15) >> self.shift) as usize;
        while self.entries[i].key != key && self.entries[i].key != 0 { i = (i + 1) & self.mask; }
        i
    }
}

fn main() {
    let n: u64 = std::env::args().nth(1).map_or(1000, |s| s.parse().unwrap());
    let mut bits = 4;
    while 1u64 << bits < 2 * n { bits += 1; }
    let mut m = Map { entries: vec![Entry { key: 0, value: 0 }; 1 << bits], mask: (1 << bits) - 1, shift: 64 - bits, count: 0 };
    let (mut seed, limit, mut sum) = (1u64, 2 * n, 0u64);
    let mut found = 0;
    for i in 0..n {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let key = (seed >> 20) % limit + 1;
        let e = m.find(key);
        if m.entries[e].key == 0 { m.entries[e].key = key; m.count += 1; }
        m.entries[e].value += i;
    }
    for _ in 0..3 * n {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let e = m.find((seed >> 20) % limit + 1);
        if m.entries[e].key != 0 { found += 1; sum = sum.wrapping_add(m.entries[e].value); }
    }
    println!("{} {} {}", m.count, found, sum);
}
