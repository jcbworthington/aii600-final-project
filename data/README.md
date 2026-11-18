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

## Files the notebook reads

EIA-930 balance rows for PJM. Public domain. Built by `build_data.py`. One row is one hour. 42,768 hours, 1 January 2022 through 17 November 2026.

- `pjm_hourly.csv`
- SHA-256 `c653520b450798111766ab3628c3dc2d4a1eb493b808dbe7e3d2bbb956a3e56c`

Day-ahead GFS temperature, `temperature_2m_previous_day1`, from the Open-Meteo Previous Runs API with `models=gfs_seamless`. Built by `fetch_temps.py`. One row is one hour at one zone point. Name Open-Meteo and NCEP GFS if these files are republished. The archive is blank from 29 December 2023 through 19 January 2024.

- `temps/<zone>.csv` for the twenty PJM zones. The fit uses AEP, DOM, CE, ATSI, and AP.
- SHA-256 AEP `7943c2660ef047d5dfdb9a794776ce0577ace5c7b37b4517d3dae303151a1ddd`
- SHA-256 DOM `0734eedf2ae0792061969c1a98925742adb35b88fba835499a80a3500dbb0659`
- SHA-256 CE `ecd7acf23c122a0a520be5509a5d59a0a6f1b79ed133d17a8af4c0cf13230185`
- SHA-256 ATSI `cb27e1ad7289ef97b004269c4530dd7bd84005f19608c2c07a32e6cf32f23950`
- SHA-256 AP `5203eef65d886c668aaea1bb14785523241603f636b993dec59f6790bfb95da3`

PJM Data Miner 2, Hourly Load: Metered, exported one calendar year at a time for 2022, 2023, and 2024. PJM does not allow these files to be republished. They stay off the `data` release. The weights are the zone totals with the RTO row removed.

- `hrl_load_metered_2022.csv` SHA-256 `d98892d5dd697485d1e1b1b5d2d907e90b4303b48aa30b0e2b3eac8d21c8cd7a`
- `hrl_load_metered_2023.csv` SHA-256 `2c2216912442f0b13b7aab344fa27e51c02e47ccc7aef36a32a9bae43c7c947d`
- `hrl_load_metered_2024.csv` SHA-256 `64a6e0beeb11070f6fd41118ee979cb19a6b38e057fec4b3d6f82f2395ef2bbe`
