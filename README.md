# Iroha identities and state paths

The chain and peer modules implement compact Norito payloads from Rust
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

## Canonical contract state paths

`state_path::valid` accepts 1 through 16,384 UTF-8 bytes in the first-release NFC profile.
It checks the original spelling and rejects controls, bidi controls, whitespace and
the three reserved characters `@`, `#` and `$`. `state_path::open` and
`state_path::encode` consume and produce a complete compact Norito frame.
`open_name` accepts the distinct nominal `Name` schema with its 255-byte limit.
The frozen data originate in ICU4X 2.4.0, Unicode 18.0.0. The Rust consensus data
fingerprint is `2b7eb18c556a3448de29f92a3b90fc5ea2c9bfc25a6e6c4aebf0f07a6b51d401`.

The differential checks every single-code-point decision against the stock parser,
then checks ordering, composition, text limits, complete frames and refusal cases.
Build `iroha_model_base` and `ivm_abi` from the same pinned stock checkout, then pass
their Cargo-produced libraries.

```sh
python3 conformance/state_path/compare.py --kamotsu "$KAMOTSU" --model-rlib "$MODEL_RLIB" --abi-rlib "$ABI_RLIB"
lean conformance/state_path/Normalization.lean
kamotsu prove --item state_path::valid
```

To reproduce the frozen tables, compile the exporter with the same stock dependency
graph. Its output already includes the indexing implementation from
`conformance/state_path/table_access.mkt.in`.

```sh
rustc --edition=2024 -L "dependency=$DEPS" --extern "icu_normalizer=$ICU_RLIB" conformance/state_path/export_profile.rs -o /tmp/iroha-nfc-export
/tmp/iroha-nfc-export > src/nfc_profile.mkt
kamotsu fmt
```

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
