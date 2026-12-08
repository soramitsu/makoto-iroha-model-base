import Lean

namespace StatePath

/-- Canonical expansions concatenate into the fixed scratch: ASCII contributes one
    scalar, while non-ASCII scalars each occupy at least two UTF-8 bytes and contribute
    at most four canonical scalars. -/
theorem expansionBound (ascii other bytes expanded : Nat) (width : ascii + 2*other ≤ bytes)
    (decoded : expanded ≤ ascii + 4*other) (path : bytes ≤ 16384) : expanded ≤ 32768 := by omega

/-- Algorithmic Hangul decomposition yields valid L, V and T indices and inverts
    the two possible canonical compositions throughout the complete syllable range. -/
theorem hangulRoundTrip (offset : Nat) (inRange : offset < 11172) :
    offset/588 < 19 ∧ (offset%588)/28 < 21 ∧ offset%28 < 28 ∧
    (offset/588)*588 + ((offset%588)/28)*28 + offset%28 = offset := by omega

/-- For a stable counting-sort class, the write cursor stays inside its class
    range until every member has been written, including repeated equal classes. -/
theorem bucketBounds (start count consumed total : Nat) (range : start + count ≤ total)
    (remaining : consumed < count) : start ≤ start+consumed ∧ start+consumed < start+count ∧
    start+consumed < total := by omega

end StatePath
