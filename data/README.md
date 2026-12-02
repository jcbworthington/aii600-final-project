# Data

The files the notebook reads are not committed. When the terms let you republish them, they are assets on the GitHub release tagged `data`. The release is public. When the terms let you download the files but not republish them, do not create that release. Write the command that downloads them from the source, and say what it needs (an account, a key in `.env`, a path).

`OWNER/REPO` is your fork, the form `username/aii600-final-project`. In the clone, once:

```bash
gh repo set-default OWNER/REPO
```

Create the release from the project root, after the files are in this folder:

```bash
gh release create data data/your-file.csv --repo OWNER/REPO --title "Data" --notes "See data/README.md"
```

Add every file the notebook reads. When a file changes:

```bash
gh release upload data data/your-file.csv --repo OWNER/REPO --clobber
```

On another machine:

```bash
gh release download data --dir data --repo OWNER/REPO
```

Record a SHA-256 for each file. Replacing a file with `--clobber` does not show up in git, so update the hash in the same commit:

```bash
shasum -a 256 data/your-file.csv
```

## This project

The fork is `jcbworthington/aii600-final-project`. The release tagged `data` is the public copy of the files the terms allow to be republished: `pjm_hourly.csv` and `temps/<zone>.csv` for the twenty zones. It does not hold the three PJM metered-load files. Create it once, from the project root, if `gh release view data` does not find it:

```bash
gh release create data data/pjm_hourly.csv data/temps/*.csv --repo jcbworthington/aii600-final-project --title "Data" --notes "See data/README.md. EIA-930 is public domain. Temperature files are GFS via Open-Meteo; name Open-Meteo and NCEP GFS. PJM metered load is not included."
```

On another machine, from the project root. The release stores each CSV by its file name, not its folder, so the temperature files have to be moved into `data/temps/`:

```bash
mkdir -p data/temps data/release
gh release download data --dir data/release --repo jcbworthington/aii600-final-project
mv data/release/pjm_hourly.csv data/
mv data/release/*.csv data/temps/
```

The notebook checks the SHA-256 of each file against the list below and stops if one differs.

`pjm_hourly.csv` can also be rebuilt from EIA. The 2026 July–December file is still open, so a later download need not match this hash. The release is the snapshot the notebook ran on.

```bash
py -3.13 build_data.py
```

That reads the public-domain EIA-930 balance files at `https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/` and keeps Balancing Authority `PJM`.

The temperature files are day-ahead GFS, `temperature_2m_previous_day1`, from the Open-Meteo Previous Runs API with `models=gfs_seamless`. Name Open-Meteo and NCEP GFS if these files are republished. One call is one zone and one year:

```bash
py -3.13 fetch_temps.py CE 2024
```

Repeat for every zone in `fetch_temps.py` and for 2022, 2023, 2024, 2025, and 2026. The script appends a year it does not already see in the file.

The metered-load files are PJM Data Miner 2, Hourly Load: Metered, `hrl_load_metered`. PJM does not allow a non-member to republish them, so they stay off the release. Export one calendar year at a time from `https://dataminer2.pjm.com/feed/hrl_load_metered` and save the CSV as `data/hrl_load_metered_2022.csv`, and the same for 2023 and 2024. The feed's CSV button does this. The API needs a PJM Tools account, and no key belongs in this repository. The weights use the zone totals with the RTO row removed.

## Files the notebook reads

EIA-930 balance rows for PJM. Public domain. Built by `build_data.py`. One row is one hour. 42,768 hours, 1 January 2022 through 17 November 2026.

- `pjm_hourly.csv`
- SHA-256 `c653520b450798111766ab3628c3dc2d4a1eb493b808dbe7e3d2bbb956a3e56c`

Day-ahead GFS temperature. One row is one hour at one zone point. The archive is blank from 29 December 2023 through 19 January 2024. The notebook also drops the following week, because the weather line needs last week's degree-days.

- `temps/<zone>.csv` for the twenty PJM zones. The hourly fit uses every one of these files.
- SHA-256 AE `c3c21f230bf9f39823b70f96659a1160e3f9907823adf953baad46aec6d0ea3a`
- SHA-256 AEP `7943c2660ef047d5dfdb9a794776ce0577ace5c7b37b4517d3dae303151a1ddd`
- SHA-256 AP `5203eef65d886c668aaea1bb14785523241603f636b993dec59f6790bfb95da3`
- SHA-256 ATSI `cb27e1ad7289ef97b004269c4530dd7bd84005f19608c2c07a32e6cf32f23950`
- SHA-256 BC `2e2be3d535aac059a12eae63c1e2349c77f75035b2d9bd9401ef4c85555f40ef`
- SHA-256 CE `ecd7acf23c122a0a520be5509a5d59a0a6f1b79ed133d17a8af4c0cf13230185`
- SHA-256 DAY `84078f61316594139189897eb042cc97c0608760a83a64ed7e114c33dceffc32`
- SHA-256 DEOK `4291de7f117bd65b50016ef34086e4cbcba30cda0279aa8a365013d68526b9b8`
- SHA-256 DOM `0734eedf2ae0792061969c1a98925742adb35b88fba835499a80a3500dbb0659`
- SHA-256 DPL `b7c1c0efcd1e80c41584e62f63ca6e72281a741cdcc9ceedf0bdde5374f8ff49`
- SHA-256 DUQ `5aed92316b7c132160cf5284c6b8375b36f622d4ab8fe97cf6bdd019abfa8471`
- SHA-256 EKPC `965a674546aca3bf8dc19f96c1c617e070ae9b075fec8cc02dfc65f4070b4729`
- SHA-256 JC `fc8e6e71d6f11572ce6e19fdce21ef42021712b4ca0d9450a1a7ad5bb37124bb`
- SHA-256 ME `439532ff4b092763dee669c9c07a2ee59a138ed5e8ccc13fe194f0687f6b3eb3`
- SHA-256 PE `c2b75f88f0cf6e8c064d579f3aebf4322c84a96f4065ec355919093e590587d4`
- SHA-256 PEP `2ef076cfb8954c59c871777f0578d22e92cecea66c4f10283c28add655e10214`
- SHA-256 PL `5582489712c27c8c80a4e1f7de4175cda8e31c7ef0be8d560cb622b617d61b13`
- SHA-256 PN `c122ea75e2116ae18cb27a610d9e8acb0a8621b807a324d3d2df10eaaf698993`
- SHA-256 PS `c82d200b00a1b80ad6c05f54b2680b84b16dd7155380fe47769d095ca7c634c1`
- SHA-256 RECO `a1c7457a610abf84b8e05debdfcb0e58e1466dc470848b6ec45ad410f5a03c54`

PJM Data Miner 2, Hourly Load: Metered, for 2022, 2023, and 2024. These stay off the `data` release. The export steps are above. The weights are the zone totals with the RTO row removed.

- `hrl_load_metered_2022.csv` SHA-256 `d98892d5dd697485d1e1b1b5d2d907e90b4303b48aa30b0e2b3eac8d21c8cd7a`
- `hrl_load_metered_2023.csv` SHA-256 `2c2216912442f0b13b7aab344fa27e51c02e47ccc7aef36a32a9bae43c7c947d`
- `hrl_load_metered_2024.csv` SHA-256 `64a6e0beeb11070f6fd41118ee979cb19a6b38e057fec4b3d6f82f2395ef2bbe`
