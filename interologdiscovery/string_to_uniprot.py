"""Module to convert STRING IDs to Uniprot accessions using the Uniprot REST API."""

import io
import time

import pandas as pd
import requests


def string_to_uniprot(ids: list[str]) -> pd.DataFrame:
    """From the list of given STRING IDs, try to find the Uniprot accession and return them as a list."""
    job = requests.post(
        "https://rest.uniprot.org/idmapping/run",
        data={"from": "STRING", "to": "UniProtKB", "ids": ",".join(ids)},
    ).json()["jobId"]

    while True:
        s = requests.get(
            f"https://rest.uniprot.org/idmapping/status/{job}", allow_redirects=False
        ).json()
        if s.get("jobStatus") in (None, "FINISHED"):
            break
        time.sleep(2)

    res = requests.get(
        f"https://rest.uniprot.org/idmapping/uniprotkb/results/stream/{job}",
        params={"format": "tsv", "fields": "accession,reviewed,gene_names,organism_id"},
    )

    df = pd.read_csv(io.StringIO(res.text), sep="\t").drop_duplicates(
        "From", keep="first"
    )
    print(df)
    return df


def add_uniprot_column(df: pd.DataFrame) -> pd.DataFrame:
    """Find uniprot accession for each protein and add them as a column."""
    uniprot_mapping = string_to_uniprot(df["identifier"].tolist())
    print(set(df["identifier"].tolist()).difference(set(uniprot_mapping["From"])))
    # print(set(uniprot_mapping["From"].tolist()).difference(set(df["identifier"])))
    # Note: inner join might be preferred.
    # df = df.merge(uniprot_mapping, right_on="From", left_on="identifier", how="left")
    df = df.merge(uniprot_mapping, right_on="From", left_on="identifier", how="inner")
    return df


if __name__ == "__main__":

    df = pd.read_csv(
        "./nodes_mouse.tsv", sep="\t"
    )  # .drop_duplicates("identifier", keep="first")
    df = add_uniprot_column(df)
    df.to_csv("uniprot_mouse.csv", index=False)

    df = pd.read_csv(
        "./nodes_human.tsv", sep="\t"
    )  # .drop_duplicates("identifier", keep="first")
    df = add_uniprot_column(df)
    df.to_csv("uniprot_human.csv", index=False)
