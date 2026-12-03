#!/usr/bin/env python3
"""Compare Makoto compact identities against the Rust model's immutable wire capture."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]
FIXTURE = "crates/iroha_data_model/tests/fixtures/base_model_wire_identity_frames.json"


def consumer(iroha):
    records = json.loads((iroha / FIXTURE).read_text())
    cases = {row["case"]: row for row in records}
    chain, peer = cases["chain"], cases["peer"]
    # Read typed inputs independently of bare_hex. The peer JSON is a
    # multicodec Ed25519 public key with a 32-byte payload.
    label = json.loads(chain["json"]).encode("ascii")
    tagged_key = bytes.fromhex(json.loads(peer["json"]))
    if len(tagged_key) != 35 or tagged_key[:3] != bytes.fromhex("ed0120"):
        raise ValueError("expected the Rust Ed25519 fixture")
    key = tagged_key[3:]
    chain_wire = bytes.fromhex(chain["bare_hex"])
    peer_wire = bytes.fromhex(peer["bare_hex"])
    for row, wire in ((chain, chain_wire), (peer, peer_wire)):
        frame = bytes.fromhex(row["frame_hex"])
        if frame[:6] != b"NRT0\x00\x00" or frame[39] != 2 or frame[40:] != wire:
            raise ValueError(f"{row['case']} fixture no longer uses compact Norito")
    return f"""fn main() -> u8 {{
    let label: [u8; {len(label)}] = {list(label)};
    let chain: [u8; {len(chain_wire)}] = {list(chain_wire)};
    let key: [u8; 32] = {list(key)};
    let peer: [u8; {len(peer_wire)}] = {list(peer_wire)};
    let span = match chain_id::decode(&chain, 0, chain.len()) {{
        Some(v) => v,
        None => {{ return 1; }}
    }};
    if span.end != chain.len() || span.start + label.len() != span.end {{
        return 2;
    }}
    let mut i: usize = 0;
    while i < label.len()
        invariant i <= label.len()
        decreases label.len() - i
    {{
        if chain[span.start + i] != label[i] {{ return 3; }}
        i += 1;
    }}
    let mut chain_out = [0u8; {len(chain_wire)}];
    let a = chain_id::encode(&mut chain_out, 0, &label);
    if a != Some(chain.len()) || chain_out != chain {{ return 4; }}
    let decoded = peer_id::ed25519_key(&peer, 0, peer.len());
    if decoded != Some(key) {{ return 5; }}
    let mut peer_out = [0u8; {len(peer_wire)}];
    let b = peer_id::write_ed25519(&mut peer_out, 0, &key);
    if b != Some(peer.len()) || peer_out != peer {{ return 6; }}
    0
}}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iroha", type=Path, required=True)
    parser.add_argument("--kamotsu", type=Path, required=True)
    args = parser.parse_args()
    kamotsu = args.kamotsu.resolve()
    with tempfile.TemporaryDirectory(prefix="model-base-") as tmp:
        root = Path(tmp).resolve()
        package = json.dumps(os.path.relpath(PACKAGE, root), ensure_ascii=False)
        (root / "Kamotsu.toml").write_text(f"""[package]
name = "model_vectors"
version = "0.1.0"
edition = "2027"
[toolchain]
makoto = "0.1.0"
[dependencies]
iroha_model_base = {{ path = {package} }}
""")
        (root / "src").mkdir()
        (root / "src/main.mkt").write_text(consumer(args.iroha))
        for cmd in ([kamotsu, "run"], [kamotsu, "build"], [root / "target/debug/model_vectors"]):
            subprocess.run(cmd, cwd=root, check=True)
    print("Interpreter and checked native code matched Rust ChainId and Ed25519 PeerId in both directions.")


if __name__ == "__main__":
    main()
