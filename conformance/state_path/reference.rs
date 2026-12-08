//! Produce each expected verdict and exact frame using the original model and ABI.
use iroha_model_base::{name::Name, state_path::StatePath};
use ivm_abi::codec::{decode_canonical_norito, encode_canonical_norito};
use std::{
    io::{self, Read, Write},
    str::FromStr,
};

fn word(data: &mut impl Read) -> u32 {
    let mut b = [0; 4];
    data.read_exact(&mut b).unwrap();
    u32::from_le_bytes(b)
}
fn main() {
    let mut input = io::stdin().lock();
    let mut output = io::BufWriter::new(io::stdout().lock());
    if std::env::args().nth(1).as_deref() == Some("--scalars") {
        output.write_all(&u32::MAX.to_le_bytes()).unwrap();
        for base in (0..=0x10ffff).step_by(8) {
            let mut bits = 0u8;
            for off in 0..8u32 {
                if let Some(ch) = char::from_u32(base + off) {
                    let mut buf = [0; 4];
                    if StatePath::from_str(ch.encode_utf8(&mut buf)).is_ok() {
                        bits |= 1 << off;
                    }
                }
            }
            output.write_all(&[bits]).unwrap();
        }
        return;
    }
    let n = word(&mut input);
    if std::env::args().nth(1).as_deref() == Some("--names") {
        output.write_all(&(u32::MAX - 1).to_le_bytes()).unwrap();
        output.write_all(&n.to_le_bytes()).unwrap();
        for _ in 0..n {
            let size = word(&mut input) as usize;
            let mutation = word(&mut input);
            let mut src = vec![0; size];
            input.read_exact(&mut src).unwrap();
            let mut frame = std::str::from_utf8(&src).ok().map_or_else(Vec::new, |s| {
                if let Ok(name) = Name::from_str(s) {
                    return encode_canonical_norito(&name).unwrap();
                }
                let mut f = encode_canonical_norito(&s.to_owned()).unwrap();
                let nominal = encode_canonical_norito(&Name::from_str("x").unwrap()).unwrap();
                f[6..22].copy_from_slice(&nominal[6..22]);
                f
            });
            mutate(&mut frame, mutation);
            let accepted = decode_canonical_norito::<Name>(&frame).is_ok();
            for field in [frame.len() as u32, u32::from(accepted)] {
                output.write_all(&field.to_le_bytes()).unwrap();
            }
            output.write_all(&frame).unwrap();
        }
        return;
    }
    output.write_all(&n.to_le_bytes()).unwrap();
    for _ in 0..n {
        let size = word(&mut input) as usize;
        let mutation = word(&mut input);
        let mut src = vec![0; size];
        input.read_exact(&mut src).unwrap();
        let path = std::str::from_utf8(&src)
            .ok()
            .and_then(|s| StatePath::from_str(s).ok());
        let original = path
            .as_ref()
            .map(|p| encode_canonical_norito(p).unwrap())
            .unwrap_or_default();
        let mut frame = if original.is_empty() {
            if let Ok(s) = std::str::from_utf8(&src) {
                // Reuse the genuine string encoder for a canonical text payload. The
                // nominal StatePath decoder independently determines its admissibility.
                let mut raw = encode_canonical_norito(&s.to_owned()).unwrap();
                let known = encode_canonical_norito(&StatePath::from_str("x").unwrap()).unwrap();
                raw[6..22].copy_from_slice(&known[6..22]);
                raw
            } else {
                vec![]
            }
        } else {
            original.clone()
        };
        mutate(&mut frame, mutation);
        let accepted = decode_canonical_norito::<StatePath>(&frame).is_ok();
        for field in [
            size as u32,
            original.len() as u32,
            frame.len() as u32,
            u32::from(accepted),
        ] {
            output.write_all(&field.to_le_bytes()).unwrap();
        }
        output.write_all(&src).unwrap();
        output.write_all(&original).unwrap();
        output.write_all(&frame).unwrap();
    }
}

fn mutate(frame: &mut Vec<u8>, mutation: u32) {
    match mutation {
        0 => {}
        1 => frame[31] ^= 1,
        2 => frame[6] ^= 1,
        3 => frame[39] = 0,
        4 => {
            frame.pop();
        }
        5 => frame.push(0),
        6 => frame[22] = 1,
        7 => frame[0] = 0,
        _ => panic!("unknown probe"),
    }
}
