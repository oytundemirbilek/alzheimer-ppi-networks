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

    def partner_network(
        self,
        central_network: pd.DataFrame,
        taxon_id: int,
        minimum_score: int = 400,
    ) -> pd.DataFrame:
        protein_identifiers = central_network["stringId_A"].tolist()
        identifiers_str = "\r".join(protein_identifiers)
        response = requests.post(
            f"{self.API_URL}/network",
            data={
                "identifiers": identifiers_str,
                "species": taxon_id,
                "required_score": minimum_score,
                "network_flavor": "typed",
                "caller_identity": self.caller_identity,
            },
        )
        response.raise_for_status()
        return pd.read_csv(io.StringIO(response.text), sep="\t")


if __name__ == "__main__":
    cli = StringNetworkClient("oytun.demirbilek@bogazici.edu.tr")
    central_network = cli.interaction_network("APP", 9606, partner_limit=50)
    print(central_network)
    print(central_network.columns)
    full_network = cli.partner_network(central_network, 9606)
    print(full_network)
    print(full_network.columns)
    full_network.to_csv("./data/human_app_network_mini.csv", index=False)
