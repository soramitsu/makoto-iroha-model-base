# Iroha chain and peer identities

This library implements the compact Norito payloads for two types from Rust
`iroha_model_base`. The caller selects compact layout from the enclosing
protocol or frame. Pass exactly one record using an exclusive end offset.

| Module | Read | Write |
| --- | --- | --- |
| [chain_id](src/chain_id.spec.mkt) | `decode(&data, start, end)` returns the original label's byte range | `encode(&mut out, at, &label)` |
| [peer_id](src/peer_id.spec.mkt) | `ed25519_key(&data, start, end)` returns 32 Ed25519 bytes. `secp256k1_key(&data, start, end)` returns 33 compressed secp256k1 bytes | `write_ed25519(&mut out, at, &key)` |

Both writers return the exclusive end or `None` if the value does not fit.
Both readers reject trailing bytes within the supplied record.

A `ChainId` wraps a case-sensitive ASCII label in a length-prefixed field.
The nested string has its own compact length. The
[primitive validator](https://github.com/soramitsu/makoto-iroha-primitives)
checks the label. A chain label and the binary transaction network identifier
have different representations.

The 75-byte Ed25519 `PeerId` wraps one public key field. The field contains
a sequence count followed by 33 individually framed bytes, beginning with
algorithm zero. A 77-byte secp256k1 record uses algorithm one and a compressed 33-byte public key. A single-signatory account controller has the same record
after its variant tag. These functions check wire structure only. Callers
must validate the point, authenticate signatures and enforce membership
separately. Other key algorithms and the rest of the Rust model remain
outside this port.

## Compare with Rust

From this directory, supply a Rust Iroha checkout and a Kamotsu binary.

```sh
kamotsu test
python3 conformance/compare.py --iroha /path/to/iroha --kamotsu "$(command -v kamotsu)"
```

The comparison reads the Rust model's `chain` and `peer` cases in
`crates/iroha_data_model/tests/fixtures/base_model_wire_identity_frames.json`.
It reads the expected label and public key from the typed JSON independently
of the binary capture. The interpreter and a checked native executable must
decode those values and reproduce every compact payload byte. Unit tests
also cover malformed records, output capacity and the 127/128-byte length
transition. These checks establish fixture agreement only.

## Use with Kamotsu

This [Makoto](https://github.com/soramitsu/makoto) source library uses the package name `iroha_model_base`. With a matching Kamotsu toolchain on your path, run these commands from a directory for sibling checkouts.

```sh
git clone https://github.com/soramitsu/makoto-iroha-primitives.git iroha_primitives
git clone https://github.com/soramitsu/makoto-num-bigint.git num_bigint
git clone https://github.com/soramitsu/makoto-norito.git norito
git clone https://github.com/soramitsu/makoto-sha2.git sha2
git clone https://github.com/soramitsu/makoto-simdutf8.git simdutf8
git clone https://github.com/soramitsu/makoto-iroha-model-base.git iroha_model_base
kamotsu --package iroha_model_base check
kamotsu --package iroha_model_base test
```

A sibling application can import the package from its `Kamotsu.toml`.

```toml
[dependencies]
iroha_model_base = { path = "../iroha_model_base" }
```

## License

[Apache License 2.0](LICENSE).

`peer_id::bls_normal_key` opens a tagged, 48-byte compact BLS-normal identity. The consuming genesis or certificate verifier checks the point and proof.
