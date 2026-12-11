"""Module for interacting with the STRING database API to retrieve homology information."""

import io

import pandas as pd
import requests


class StringHomologyClient:
    """Client for interacting with the STRING database API to retrieve homology information."""

    API_URL = "https://string-db.org/api/tsv"

    def __init__(self, caller_identity: str):
        self.caller_identity = caller_identity

    def _post(self, endpoint: str, parameters: dict) -> pd.DataFrame:
        parameters["caller_identity"] = self.caller_identity
        response = requests.post(f"{self.API_URL}/{endpoint}", data=parameters)
        response.raise_for_status()
        return pd.read_csv(io.StringIO(response.text), sep="\t")

    def map_to_string_ids(self, uniprot_ids: list[str], taxon_id: int) -> pd.DataFrame:
        mapping = self._post(
            "get_string_ids",
            {
                "identifiers": "\r".join(uniprot_ids),
                "species": taxon_id,
                "limit": 1,
            },
        )
        return mapping

    def best_homologs(
        self, string_ids: list[str], source_taxon_id: int, target_taxon_id: int
    ) -> pd.DataFrame:
        return self._post(
            "homology_best",
            {
                "identifiers": "\r".join(string_ids),
                "species": source_taxon_id,
                "species_b": target_taxon_id,
            },
        )


if __name__ == "__main__":
    client = StringHomologyClient("oytun.demirbilek@bogazici.edu.tr")
    human_network_data = pd.read_csv("./data/human_app_network_mini.csv")
    string_ids_a = human_network_data["stringId_A"].tolist()
    string_ids_b = human_network_data["stringId_B"].tolist()
    string_ids = list(set(string_ids_a + string_ids_b))
    # human_mapping = client.map_to_string_ids(human_uniprot_ids, taxon_id=9606)
    print(string_ids)
    human2mouse_homologs = client.best_homologs(string_ids, 9606, 10090)
    print(human2mouse_homologs)
    print(human2mouse_homologs.columns)
    human2mouse_homologs.to_csv("./data/human2mouse_homologs.csv", index=False)

    mouse_network_data = pd.read_csv("./data/mouse_app_network_mini.csv")
    string_ids_a = mouse_network_data["stringId_A"].tolist()
    string_ids_b = mouse_network_data["stringId_B"].tolist()
    string_ids = list(set(string_ids_a + string_ids_b))
    # human_mapping = client.map_to_string_ids(human_uniprot_ids, taxon_id=9606)
    print(string_ids)
    mouse2human_homologs = client.best_homologs(string_ids, 10090, 9606)
    print(mouse2human_homologs)
    print(mouse2human_homologs.columns)
    mouse2human_homologs.to_csv("./data/mouse2human_homologs.csv", index=False)
