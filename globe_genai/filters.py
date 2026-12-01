# What the filter does in each case
def apply_filters(df_institutions, df_researchers, continent, country, search):
  filtered_df = df_institutions.copy()

  if continent != "All":
      filtered_df = filtered_df[filtered_df["Continent"] == continent]

  if country != "All":
      filtered_df = filtered_df[filtered_df["Country"] == country]

  term = search.strip()

  # Checking which institutions match the filter
  if term:
      institution_names = (filtered_df["University / Institute"].fillna("").astype(str))
      continent_names = (filtered_df["Continent"].fillna("").astype(str))

      found_institutions = (
          institution_names.str.contains(term, case=False, na=False)
          |
          continent_names.str.contains(term, case=False, na=False)
      )

      institution_ids = set(
          filtered_df.loc[found_institutions, "institution_id"].dropna()
      )

      available_ids = set(
          filtered_df["institution_id"].dropna()
      )

      available_researchers = df_researchers[
          df_researchers["institution_id"].isin(available_ids)
      ]

      found_researchers = (
          available_researchers["Research Name"]
          .fillna("")
          .astype(str)
          .str.contains(
              term,
              case=False,
              regex=False,
              na=False
          )
      )

      researcher_ids = set(
          available_researchers.loc[
              found_researchers,
              "institution_id"
          ].dropna()
      )

      found_ids = institution_ids | researcher_ids

      filtered_df = filtered_df[
          filtered_df["institution_id"].isin(found_ids)
      ]

  return filtered_df