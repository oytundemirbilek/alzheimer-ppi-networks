"""Module for interacting with the STRING database API to retrieve protein-protein interaction networks."""

import io

import pandas as pd
import requests


class StringNetworkClient:
    API_URL = "https://string-db.org/api/tsv"

    def __init__(self, caller_identity: str):
        self.caller_identity = caller_identity

    def interaction_network(
        self,
        protein_identifier: str,
        taxon_id: int,
        minimum_score: int = 400,
        partner_limit: int = 50,
    ) -> pd.DataFrame:
        response = requests.post(
            f"{self.API_URL}/interaction_partners",
            data={
                "identifiers": protein_identifier,
                "species": taxon_id,
                "required_score": minimum_score,
                "limit": partner_limit,
                "network_flavor": "typed",
                "caller_identity": self.caller_identity,
            },
        )
        response.raise_for_status()
        return pd.read_csv(io.StringIO(response.text), sep="\t")


if __name__ == "__main__":
    network = StringNetworkClient(
        "oytun.demirbilek@bogazici.edu.tr"
    ).interaction_network("APP", 10090, partner_limit=5000)
    print(network)
    print(network.columns)
    network.to_csv("./data/mouse_app_network.csv", index=False)
