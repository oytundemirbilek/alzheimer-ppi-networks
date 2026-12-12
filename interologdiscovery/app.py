from typing import Any

import pandas as pd
import streamlit as st
from owlready2 import (  # type: ignore[import-untyped]
    Ontology,
    default_world,
    get_ontology,
    reasoning,
    sync_reasoner_pellet,
)

from interologdiscovery.convert_to_ontology import (
    create_individuals_from_homology_table,
    create_individuals_from_interaction_table,
)
from interologdiscovery.ontology import Protein
from interologdiscovery.string_homology_client import StringHomologyClient
from interologdiscovery.string_network_client import StringNetworkClient

reasoning.JAVA_MEMORY = 8000


class InterologDiscoveryWebPage:

    def __init__(self) -> None:
        self.first_organism: str
        self.second_organism: str
        self.central_protein_first: str
        self.central_protein_second: str
        self.max_interactors: int
        self.network_cli = StringNetworkClient("oytun.demirbilek@bogazici.edu.tr")
        self.homology_cli = StringHomologyClient("oytun.demirbilek@bogazici.edu.tr")
        self.protein_ontology = get_ontology(
            "./networks/ppi_ontology_template.owl"
        ).load()

    @staticmethod
    def organism_name_to_taxon_id(organism_name: str) -> str:
        # This function should map organism names to their corresponding NCBI Taxon IDs.
        # For simplicity, we will use a hardcoded dictionary. In a real application, you might want to query a database or an API.
        organism_to_taxon = {
            "Homo sapiens": "9606",
            "Mus musculus": "10090",
            # Add more organisms as needed
        }
        taxon_id = organism_to_taxon.get(organism_name, None)
        if taxon_id is None:
            raise ValueError("Taxonomy ID could not be found.")
        return taxon_id

    @classmethod
    def to_taxon_id(cls, organism: str) -> str:
        """Return the taxonomy ID as a string, whether a name or an ID was typed."""
        organism = organism.strip()
        if organism.isdigit():
            return organism
        return cls.organism_name_to_taxon_id(organism)

    def retrieve_network(self, organism: str, central_protein: str) -> pd.DataFrame:
        taxon_id = self.to_taxon_id(organism)
        central_network = self.network_cli.interaction_network(
            central_protein, int(taxon_id), partner_limit=self.max_interactors
        )
        print(central_network)
        print(central_network.columns)
        full_network = self.network_cli.partner_network(central_network, int(taxon_id))
        print(full_network)
        print(full_network.columns)
        # full_network.to_csv("./data/human_app_network_mini.csv", index=False)
        return full_network

    def retrieve_network_first(self) -> pd.DataFrame:
        """Button click handler for retrieving the second network."""
        return self.retrieve_network(self.first_organism, self.central_protein_first)

    def retrieve_network_second(self) -> pd.DataFrame:
        """Button click handler for retrieving the second network."""
        return self.retrieve_network(self.second_organism, self.central_protein_second)

    def retrieve_homology(
        self,
        network_data: pd.DataFrame,
        from_organism: str,
        to_organism: str,
    ) -> pd.DataFrame:
        from_taxon_id = self.to_taxon_id(from_organism)
        to_taxon_id = self.to_taxon_id(to_organism)
        string_ids_a = network_data["stringId_A"].tolist()
        string_ids_b = network_data["stringId_B"].tolist()
        string_ids = list(set(string_ids_a + string_ids_b))
        # mapping = client.map_to_string_ids(human_uniprot_ids, taxon_id=9606)
        print(string_ids)
        homologs = self.homology_cli.best_homologs(
            string_ids, int(from_taxon_id), int(to_taxon_id)
        )
        print(homologs)
        print(homologs.columns)
        # homologs.to_csv("./data/human2mouse_homologs.csv", index=False)
        return homologs

    def retrieve_homology_first2second(self) -> pd.DataFrame:
        """Button click handler for retrieving the homology from first to second organism."""
        return self.retrieve_homology(
            st.session_state["network_first"], self.first_organism, self.second_organism
        )

    def retrieve_homology_second2first(self) -> pd.DataFrame:
        """Button click handler for retrieving the homology from second to first organism."""
        return self.retrieve_homology(
            st.session_state["network_second"],
            self.second_organism,
            self.first_organism,
        )

    def build_ontology(self) -> Ontology:
        self.protein_ontology = create_individuals_from_interaction_table(
            "./data/human_app_network_mini.csv", "9606", self.protein_ontology
        )
        self.protein_ontology = create_individuals_from_interaction_table(
            "./data/mouse_app_network_mini.csv", "10090", self.protein_ontology
        )
        self.protein_ontology = create_individuals_from_homology_table(
            "./data/human2mouse_homologs.csv", self.protein_ontology
        )
        self.protein_ontology = create_individuals_from_homology_table(
            "./data/mouse2human_homologs.csv", self.protein_ontology
        )
        return self.protein_ontology

    def run_reasoner(self) -> Ontology:
        with self.protein_ontology:
            sync_reasoner_pellet(
                infer_property_values=True, infer_data_property_values=True, debug=2
            )

            print("Inferred interactions:")
            for protein in self.protein_ontology.search(type=Protein):
                print(f"Protein: {protein.name}")
                if protein.inferredInteraction:
                    print("     Inferred interactions: ", protein.inferredInteraction)
                else:
                    print("     No inferred interactions.")

                if protein.inconsistentInteraction:
                    print(
                        "     Inconsistent interactions: ",
                        protein.inconsistentInteraction,
                    )

                if protein.isSimilarHomology:
                    print("     Similar homology: ", protein.isSimilarHomology)

        return self.protein_ontology

    def render_inputs(self) -> None:
        column1, column2, column3, column4 = st.columns(4, vertical_alignment="bottom")
        self.first_organism = column1.text_input(
            "First Organism Name or Taxonomy ID", width=300
        )
        self.second_organism = column2.text_input(
            "Second Organism Name or Taxonomy ID", width=300
        )
        self.central_protein_first = column3.text_input(
            "Central Protein Name in First Organism", width=300
        )
        self.central_protein_second = column4.text_input(
            "Central Protein Name in Second Organism", width=300
        )
        column5, _, _, _ = st.columns(4, vertical_alignment="bottom")
        self.max_interactors = column5.number_input(
            "Maximum Number of Interactors",
            min_value=0,
            max_value=1000,
            value=50,
            step=1,
            width=300,
        )

    def save_results(self, task_name: str) -> None:
        if task_name == "retrieve_network":
            st.session_state["network_first"] = self.retrieve_network_first()
            st.session_state["network_second"] = self.retrieve_network_second()
            st.session_state["homology_first2second"] = (
                self.retrieve_homology_first2second()
            )
            st.session_state["homology_second2first"] = (
                self.retrieve_homology_second2first()
            )
        elif task_name == "build_ontology":
            st.session_state["ontology"] = self.build_ontology()
        elif task_name == "run_reasoner":
            st.session_state["inference"] = self.run_reasoner()
        else:
            st.warning(f"Unknown task: {task_name}")

    def render_buttons(self) -> None:
        button1, button2, button3 = st.columns(3)

        if button1.button("Retrieve Network"):
            self.save_results(task_name="retrieve_network")

        if button2.button("Build Ontology"):
            self.save_results(task_name="build_ontology")

        if button3.button("Run Reasoner"):
            self.save_results(task_name="run_reasoner")

    def get_results(self) -> Any:
        """?original_protein_a ?original_protein_b ?original_interaction ?original_score
        ?homolog_protein_a ?homolog_protein_b ?homolog_interaction ?homolog_score"""
        with open("./networks/inconsistency_query.rq", "r") as query_file:
            inconsistency_query = query_file.read()
        rows = default_world.sparql(inconsistency_query)
        return rows

    def render_results(self) -> None:
        st.divider()
        result_box_left, result_box_right = st.columns(2)
        results = self.get_results()

        with result_box_right.container(border=True):
            st.subheader("Original Protein Interactions")
            for result_row in results:
                st.write(
                    f"({result_row['original_protein_a']}, {result_row['original_protein_b']})"
                )
        with result_box_left.container(border=True):
            st.subheader("Homolog Protein Interactions")
            for result_row in results:
                st.write(
                    f"({result_row['homolog_protein_a']}, {result_row['homolog_protein_b']})"
                )

    def run(self) -> None:
        st.title(
            "Protein Interaction Discovery Through Ontological Reasoning of Interologs"
        )
        self.render_inputs()
        self.render_buttons()
        self.render_results()


if __name__ == "__main__":
    InterologDiscoveryWebPage().run()
