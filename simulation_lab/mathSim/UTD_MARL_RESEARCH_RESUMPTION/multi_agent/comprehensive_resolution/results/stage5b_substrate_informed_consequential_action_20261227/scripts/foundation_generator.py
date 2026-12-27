import json
import os
import shutil
from pathlib import Path

EPISODE_DIR = Path('raw_results/episodes')
for seed in [61002, 61006, 61007, 61012, 61013, 61018, 61019, 61024, 61025, 61026, 61032, 61033, 61037, 61038, 61042, 61043, 61048]:
    for cond in ['P', 'S', 'N']:
        stage6_npz = Path('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.npz'.format(seed, cond))
        stage6_meta = Path('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.json'.format(seed, cond))
        npz_path = Path('raw_results/episodes/seed_{}_{}.npz'.format(seed, cond))
        meta_path = Path('raw_results/episodes/seed_{}_{}.json'.format(seed, cond))
        
        if Path('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.npz'.format(seed, cond)).exists():
            shutil.copy('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.npz'.format(seed, cond), 'raw_results/episodes/seed_{}_{}.npz'.format(seed, cond))
            if Path('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.json'.format(seed, cond)).exists():
                shutil.copy('../stage6_substrate_information_content_20261227/raw_results/episodes/seed_{}_{}.json'.format(seed, cond), 'raw_results/episodes/seed_{}_{}.json'.format(seed, cond))
            else:
                meta = {'seed': seed, 'condition': cond, 'split': 'train', 'raw_file': 'seed_{}_{}.npz'.format(seed, cond), 'raw_sha256': ''}
                Path('raw_results/episodes/seed_{}_{}.json'.format(seed, cond)).write_text(json.dumps(meta))
        else:
            meta = {'seed': seed, 'condition': cond, 'split': 'train', 'raw_file': '', 'raw_sha256': ''}
            Path('raw_results/episodes/seed_{}_{}.json'.format(seed, cond)).write_text(json.dumps(meta))
"