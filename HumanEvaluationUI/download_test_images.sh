#!/usr/bin/env bash
# Download test placeholder images for UI testing
set -e
cd "$(dirname "$0")/test_screenshots"

BASE="https://raw.githubusercontent.com/yanyanzheng96/url_figures/main/icml_26/big_figure"

MODELS="gemini gpt5 gpt5chat gpt5mini claude35sonnet claude3opus opus4 sonnet45"
TASK_IDS="symbolic_pattern_3 artistic_writing_words_18 artistic_writing_sentences_25 symbolic_single_shape_2 twist_cube wave starfish bar_stool rooftop"
SUBDIRS="symbolic_easy symbolic_medium symbolic_hard geometry_easy geometry_medium geometry_hard artistic_easy artistic_medium artistic_hard"

# Convert to arrays
task_arr=($TASK_IDS)
sub_arr=($SUBDIRS)

count=0
total=72

for model in $MODELS; do
  i=0
  for task_id in $TASK_IDS; do
    subdir="${sub_arr[$i]}"
    url="$BASE/$subdir/${model}_${task_id}_cropped.png"
    dest="$model/${task_id}.png"
    count=$((count + 1))
    echo "[$count/$total] $dest"
    curl -sL -o "$dest" "$url" &
    if [ $((count % 10)) -eq 0 ]; then
      wait
    fi
    i=$((i + 1))
  done
done
wait

echo ""
echo "Done! Downloaded $count images."
find . -name "*.png" | wc -l
