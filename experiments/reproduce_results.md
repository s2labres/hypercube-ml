## How to reproduce results from "Beyond the TESSERACT"

The experiments are very data intensive. Run every command from the root of
the repository, in a Python 3.12 environment with the package installed
(`pip install .`).

Where a paper value differs from what the code does by default, `--published`
restores what was done for the paper.

To check that the code runs without the real data, generate a synthetic data
directory. Its results mean nothing.

`python -m experiments.mock_data mock/data`

### Timestamps (Section IV)

Figure 3 (resample first to rebuild the datasets, which overwrites them):

`python -m experiments.timestamps.experiment_1.dataset_sampler`

`python -m experiments.timestamps.experiment_1.figure_3_generator`

Tables II and III:

`python -m experiments.timestamps.experiment_2.table_2_generator`

`python -m experiments.timestamps.experiment_2.table_3_generator`

### Temporal luck (Sections II and V)

1. `python -m experiments.temporal_luck.motivational.train_all`
2. `python -m experiments.temporal_luck.motivational.evaluate_all`

Figures 4 and 9:
`python -m experiments.temporal_luck.motivational.motivational_plots {classifier} {APIGraph|Transcendent}`

Figures 1 and 5:
`python -m experiments.temporal_luck.motivational.comparison_plots`

Figure 2:
`python -m experiments.family_overlap.figure_2_generator`

Table IV:
`python -m experiments.temporal_luck.aut.compute_all_auts`

Figures 1, 4, 5 and 9 read the results of step 2. Figure 5 needs the false
positive rate, so results computed by earlier versions must be recomputed.

### App markets (Section VI)

Sample the hashes (this overwrites `data/app_markets/shas`), then extract the
features of the sampled apps into
`data/app_markets/datasets/{configuration}/{train|test}_compressed_*`.

`python -m experiments.markets.generate_datasets data/latest_with-added-date.csv`

Table V:
`python -m experiments.markets.table_5_generator`

Table VI:

`python -m experiments.markets.evaluate_all_scenarios DrebinSVM DeepDrebin HCC RAMDA MalScan`

`python -m experiments.markets.table_6_generator`

By default apps are labelled with VTT=2 and apps listed both on GooglePlay and
on a third-party market (Anzhi, AppChina) are excluded. With `--published`,
they are kept when sampling, and evaluation uses VTT=4 and 5 HCC epochs.

### VirusTotal threshold (Section VII)

`python -m experiments.vtt.dataset_sampler`

Extract the features of the sampled apps and list them in a manifest:

```json
{"apigraph/2": [["features_dir_v1", "data/vtt/apigraph_vtt2_v1_meta.json"]]}
```

Figure 6: `python -m experiments.vtt.evaluate manifest.json`

### Dataset size (Section VIII)

The population is a JSON with a `sha256`, `gp_date` and `vt_detection` per app.

`python -m experiments.sampling.dataset_sampler data/unified_gp_metadata.json`

Table VII and Figure 7, with a manifest such as
`{"stas": [["features_dir_v1", "meta_v1.json"]], "dada": [...]}`:

`python -m experiments.sampling.evaluate manifest.json`

Use `--date-type added` for datasets that are not only from GooglePlay.

Exact results require the released hashes.

To build the meta file of an existing features file:
`python -m experiments.make_meta features.json data/latest_with-added-date.csv meta.json`
