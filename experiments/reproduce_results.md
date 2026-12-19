## How to reproduce results from "Beyond the TESSERACT"

The experiments are very data intensive. Run every command from the root of
the repository, in a Python 3.12 environment with the package installed
(`pip install .`).

Where a paper value differs from what the code does by default, `--published`
restores what was done for the paper.

### Data

Download `hypercube_experiment_data.tar.gz` (11 GB, 75 GB extracted) from the
[Hypercube dataset folder](https://liveuclac-my.sharepoint.com/:f:/g/personal/ucacier_ucl_ac_uk/IgDzMmmiN5p9TKbxnEKQXil-AYUPiXFrWDpeJZlawtm0jnQ?e=P9ybkn)
and copy its `data` folder into the root of the repository:

`tar -xzf hypercube_experiment_data.tar.gz`

`cp -a hypercube_experiment_data/data .`

The archive holds the datasets of the paper, so no sampling is needed. The
sampling scripts are listed in the last section; do not run them on top of the
downloaded data, as some overwrite it.

Table V also needs the full AndroZoo list, `latest_with-added-date.csv`, which
is not in the archive. Get it from AndroZoo and place it in `data/`.

To check that the code runs without the real data, generate a synthetic data
directory. Its results mean nothing.

`python -m experiments.mock_data mock/data`

### Timestamps (Section IV)

Figure 3:
`python -m experiments.timestamps.experiment_1.figure_3_generator`

Table II (create the output folder first):
`mkdir -p experiment_outputs/timestamps`

`python -m experiments.timestamps.experiment_2.table_2_generator`

Table III:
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

Table V:
`python -m experiments.markets.table_5_generator`

Table VI:

`python -m experiments.markets.evaluate_all_scenarios DrebinSVM DeepDrebin HCC RAMDA MalScan --azoo-csv data/app_markets/androzoo_subset.csv`

`python -m experiments.markets.table_6_generator`

In the sample lists of the paper every malware has at least 4 detections, so
labelling them with VTT=2 (default) or VTT=4 is the same. `--published` also
trains HCC for 5 epochs instead of 40.

### VirusTotal threshold (Section VII)

Figure 6:
`python -m experiments.vtt.evaluate data/vtt/manifest.json`

### Dataset size (Section VIII)

Table VII and Figure 7:
`python -m experiments.sampling.evaluate data/sampling/manifest.json`

`--published` trains HCC for 20 epochs instead of 40. Use `--date-type added`
for datasets that are not only from GooglePlay.

### Sampling new datasets

These scripts need the AndroZoo list, except the last one.

Transcendent (Figure 3), overwriting `data/timestamps/experiment_1`:
`python -m experiments.timestamps.experiment_1.dataset_sampler`

App markets, overwriting `data/app_markets/shas`:
`python -m experiments.markets.generate_datasets data/latest_with-added-date.csv`

Apps listed both on GooglePlay and on a third-party market (Anzhi, AppChina)
are excluded, unless `--published` is passed.

VTT datasets:
`python -m experiments.vtt.dataset_sampler`

Dataset size:
`python -m experiments.sampling.dataset_sampler data/unified_gp_metadata.json`

Exact results require the released hashes.

After sampling, extract the features of the new apps and list them in a
manifest such as
`{"apigraph/2": [["features_dir_v1", "meta_v1.json"]]}` (VTT) or
`{"stas": [["features_dir_v1", "meta_v1.json"]]}` (dataset size).

To build the meta file of an existing features file:
`python -m experiments.make_meta features.json data/latest_with-added-date.csv meta.json`
