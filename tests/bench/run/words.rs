fn main() {
    let n: usize = std::env::args().nth(1).map_or(1, |s| s.parse::<usize>().unwrap()) << 20;
    let mut text = vec![0u8; n];
    let (mut seed, mut hash) = (1u64, 0xCBF29CE484222325u64);
    for i in 0..n {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let c = seed >> 59;
        text[i] = if c < 26 { b'a' + c as u8 } else if c < 31 { b' ' } else { b'\n' };
    }
    let (mut lines, mut words, mut found, mut counts) = (0i64, 0i64, 0i64, [0i64; 256]);
    let mut in_word = false;
    for i in 0..n {
        let c = text[i];
        counts[c as usize] += 1;
        if c == b'\n' { lines += 1; }
        if c == b' ' || c == b'\n' { in_word = false; }
        else if !in_word { in_word = true; words += 1; }
    }
    for i in 0..n - 2 {
        if text[i] == b'j' && text[i + 1] == b'o' && text[i + 2] == b'y' { found += 1; }
    }
    for i in 0..n {
        if text[i] >= b'a' && text[i] <= b'z' { text[i] -= 32; }
    }
    for i in 0..n { hash = (hash ^ text[i] as u64).wrapping_mul(0x100000001B3); }
    println!("{} {} {} {} {}", lines, words, found, counts[b'e' as usize], hash);
}
