# Data

The raw data is not committed to the repository.

## Download

Source: https://www.kaggle.com/datasets/zhangluyuan/ab-testing

1. Download the dataset from the Kaggle page (a free Kaggle account is required), or with the Kaggle CLI:

   ```
   kaggle datasets download -d zhangluyuan/ab-testing -p data/raw --unzip
   ```

2. Make sure the file is stored as:

   ```
   data/raw/ab_data.csv
   ```

## Expected file

`ab_data.csv` has 294,478 rows and five columns.

| Column | Description |
|---|---|
| user_id | Unique identifier of the user session |
| timestamp | Time of the visit (2 January to 24 January 2017) |
| group | control or treatment |
| landing_page | old_page or new_page |
| converted | 1 if the user converted, 0 otherwise |
