#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
DATA_ROOT="$PROJECT_ROOT/dataset/raw/genimage"
EXPECTED_TMP_ROOT="$HOME/gi_tmp"
VERIFICATION_REPORT="${VERIFICATION_REPORT:-$PROJECT_ROOT/dataset/manifests/verification_report.csv}"

usage() {
  echo 'Usage: bash scripts/process_generator.sh "<generator>" <archive-parts-folder>' >&2
  echo 'The archive folder must be a dedicated subfolder of ~/gi_tmp.' >&2
  exit 2
}

fail() {
  echo "ERROR: $*" >&2
  exit 1
}

[[ $# -eq 2 ]] || usage

GENERATOR="$1"
ARCHIVE_INPUT="$2"
case "$GENERATOR" in
  "Stable Diffusion V1.4") SLUG="sdv14" ;;
  "ADM") SLUG="adm" ;;
  "BigGAN") SLUG="biggan" ;;
  "Midjourney") SLUG="midjourney" ;;
  *) fail "unsupported generator: $GENERATOR" ;;
esac

ORDER=("Stable Diffusion V1.4" "ADM" "BigGAN" "Midjourney")
COMPLETED=()
for candidate in "${ORDER[@]}"; do
  if [[ "$candidate" == "$GENERATOR" ]]; then
    break
  fi
  [[ -d "$DATA_ROOT/$candidate" ]] ||
    fail "process generators in order; missing earlier subset: $DATA_ROOT/$candidate"
  COMPLETED+=("$candidate")
done
[[ -d "$DATA_ROOT" ]] || fail "dataset root not found: $DATA_ROOT"
[[ ! -e "$DATA_ROOT/$GENERATOR" ]] ||
  fail "destination already exists; refusing to overwrite: $DATA_ROOT/$GENERATOR"

[[ -d "$EXPECTED_TMP_ROOT" ]] ||
  fail "temporary folder not found: $EXPECTED_TMP_ROOT (create it and place this generator's parts in a dedicated subfolder)"
TMP_ROOT="$(realpath -e -- "$EXPECTED_TMP_ROOT")"
ARCHIVE_DIR="$(realpath -e -- "$ARCHIVE_INPUT")" ||
  fail "archive folder not found: $ARCHIVE_INPUT"
[[ -d "$ARCHIVE_DIR" ]] || fail "archive path is not a folder: $ARCHIVE_DIR"
[[ "$ARCHIVE_DIR" != "$TMP_ROOT" ]] ||
  fail "use a dedicated archive subfolder inside $TMP_ROOT, not the folder itself"
case "$ARCHIVE_DIR/" in
  "$TMP_ROOT/"*) ;;
  *) fail "archive folder must be inside $TMP_ROOT; received: $ARCHIVE_DIR" ;;
esac
case "$ARCHIVE_DIR/" in
  "$DATA_ROOT/"*) fail "archive folder must not be inside $DATA_ROOT" ;;
esac

mapfile -d '' -t ZIP_FILES < <(
  find "$ARCHIVE_DIR" -maxdepth 1 -type f -iname '*.zip' -print0
)
[[ ${#ZIP_FILES[@]} -eq 1 ]] ||
  fail "expected exactly one .zip file in $ARCHIVE_DIR; found ${#ZIP_FILES[@]}"
ZIP_FILE="${ZIP_FILES[0]}"
ZIP_BASE="$(basename -- "${ZIP_FILE%.*}")"
mapfile -d '' -t VOLUME_FILES < <(
  find "$ARCHIVE_DIR" -maxdepth 1 -type f -name "$ZIP_BASE.z[0-9][0-9]" -print0 |
    sort -zV
)
ARCHIVE_FILES=("${VOLUME_FILES[@]}" "$ZIP_FILE")

ARCHIVE_BYTES=0
for file in "${ARCHIVE_FILES[@]}"; do
  file_size="$(stat -c '%s' -- "$file")"
  ARCHIVE_BYTES=$((ARCHIVE_BYTES + file_size))
done
ARCHIVE_KIB=$(((ARCHIVE_BYTES + 1023) / 1024))
REQUIRED_KIB=$((2 * ARCHIVE_KIB + 10 * 1024 * 1024))

echo "Disk-space check (temporary extraction and dataset destination):"
df -h -- "$TMP_ROOT" "$DATA_ROOT"
AVAILABLE_KIB="$(df -Pk -- "$TMP_ROOT" | awk 'NR == 2 {print $4}')"
[[ "$AVAILABLE_KIB" =~ ^[0-9]+$ ]] || fail "could not read available space for $TMP_ROOT"
if (( AVAILABLE_KIB < REQUIRED_KIB )); then
  fail "need about $((REQUIRED_KIB / 1024 / 1024)) GiB free in $TMP_ROOT for this conservative check; found about $((AVAILABLE_KIB / 1024 / 1024)) GiB"
fi

echo "Testing ZIP archive parts: $ZIP_FILE"
unzip -tq "$ZIP_FILE"
while IFS= read -r entry; do
  case "/$entry/" in
    *"/../"*) fail "unsafe parent-directory path in ZIP archive: $entry" ;;
  esac
  [[ "$entry" != /* ]] || fail "absolute path in ZIP archive: $entry"
done < <(unzip -Z1 "$ZIP_FILE")

mkdir -p -- "$TMP_ROOT/extracted"
EXTRACT_PARENT="$(realpath -e -- "$TMP_ROOT/extracted")"
case "$EXTRACT_PARENT/" in
  "$TMP_ROOT/"*) ;;
  *) fail "extraction folder resolves outside $TMP_ROOT: $EXTRACT_PARENT" ;;
esac
EXTRACT_DIR="$EXTRACT_PARENT/$SLUG"
[[ ! -e "$EXTRACT_DIR" ]] ||
  fail "extraction destination already exists; inspect it first: $EXTRACT_DIR"
case "$EXTRACT_DIR/" in
  "$DATA_ROOT/"*) fail "refusing to extract inside $DATA_ROOT" ;;
esac

echo "Extracting to: $EXTRACT_DIR"
mkdir -- "$EXTRACT_DIR"
unzip -q "$ZIP_FILE" -d "$EXTRACT_DIR"

mapfile -d '' -t TRAIN_DIRS < <(
  find "$EXTRACT_DIR" -type d -name train -print0
)
SOURCE_ROOTS=()
for train_dir in "${TRAIN_DIRS[@]}"; do
  source_root="${train_dir%/train}"
  if [[ -d "$source_root/train/ai" &&
        -d "$source_root/train/nature" &&
        -d "$source_root/val/ai" &&
        -d "$source_root/val/nature" ]]; then
    SOURCE_ROOTS+=("$source_root")
  fi
done
[[ ${#SOURCE_ROOTS[@]} -eq 1 ]] ||
  fail "expected one extracted root with train/val and ai/nature folders; found ${#SOURCE_ROOTS[@]}"
SOURCE_ROOT="${SOURCE_ROOTS[0]}"

DEST="$DATA_ROOT/$GENERATOR"
echo "Sampling unchanged originals into: $DEST"
python scripts/subsample_genimage.py \
  --src "$SOURCE_ROOT" \
  --dst "$DEST" \
  --train 3000 \
  --val 1000 \
  --seed 42

echo "Sampled image counts:"
for split in train val; do
  for label in ai nature; do
    count="$(find "$DEST/$split/$label" -type f | wc -l)"
    printf '  %s/%s/%s: %s\n' "$GENERATOR" "$split" "$label" "$count"
  done
done

COMPLETED+=("$GENERATOR")
printf 'Running dataset verification for:'
printf ' %q' "${COMPLETED[@]}"
printf '\n'
python tests/verify_dataset.py \
  --data_root dataset/raw/genimage \
  --generators "${COMPLETED[@]}" \
  --output "$VERIFICATION_REPORT"

echo
echo "Review the verification summary above. These exact paths are proposed for deletion:"
printf '  archive: %s\n' "${ARCHIVE_FILES[@]}"
printf '  extracted tree: %s\n' "$EXTRACT_DIR"
if [[ ! -t 0 ]]; then
  echo "No interactive terminal; keeping all archive and extracted files."
  exit 0
fi
read -r -p "Type DELETE to remove only the listed archive files and extracted tree: " confirmation
if [[ "$confirmation" != "DELETE" ]]; then
  echo "Keeping archive files and extracted tree."
  exit 0
fi

echo "Deleting the listed archive files and extracted tree."
rm -- "${ARCHIVE_FILES[@]}"
rm -r -- "$EXTRACT_DIR"
echo "Cleanup complete. The sampled data remains at: $DEST"
