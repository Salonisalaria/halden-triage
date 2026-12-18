"""C1: audit halden_sample.csv and make the fixed, stratified 80/20 split."""
import numpy as np
from common import load_sample, stratified_split, save_json, RESULTS, SEED

df = load_sample()
n = len(df)

share = df["desk"].value_counts(normalize=True).round(4)
majority_desk = share.index[0]
majority_acc = float(share.iloc[0])

lengths = df["narrative"].str.len()
mask_share = float(df["narrative"].str.contains("XXXX", regex=False).mean())

first60 = df["narrative"].str[:60]
counts = first60.map(first60.value_counts())
shared_first60 = int((counts > 1).sum())          # complaints whose opening is shared with at least one other

train, test = stratified_split(df)
train[["complaint_id"]].to_csv(RESULTS / "split_train_ids.csv", index=False)
test[["complaint_id"]].to_csv(RESULTS / "split_test_ids.csv", index=False)

audit = {
    "rows": n,
    "desk_share": share.to_dict(),
    "majority_desk": majority_desk,
    "majority_baseline_accuracy": round(majority_acc, 4),
    "narrative_length_median_chars": float(lengths.median()),
    "narrative_length_p99_chars": float(np.percentile(lengths, 99)),
    "share_with_XXXX_mask": round(mask_share, 4),
    "complaints_sharing_first_60_chars": shared_first60,
    "distinct_shared_openings": int((first60.value_counts() > 1).sum()),
    "split": {"seed": SEED, "train": len(train), "test": len(test), "stratified_by": "desk"},
}
save_json(audit, "c1_audit.json")

print(f"Rows: {n}")
print("Desk share:")
print(share.to_string())
print(f"\nAlways predicting '{majority_desk}' gives accuracy {majority_acc:.3f}")
print(f"Narrative length: median {lengths.median():.0f} chars, 99th percentile {np.percentile(lengths, 99):.0f} chars")
print(f"Share containing XXXX mask: {mask_share:.3f}")
print(f"Complaints sharing their first 60 characters with another: {shared_first60} "
      f"({audit['distinct_shared_openings']} distinct openings)")
print(f"Split (seed {SEED}, stratified): train {len(train)}, test {len(test)}")
