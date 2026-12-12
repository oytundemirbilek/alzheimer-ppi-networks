"""Module for the Interolog Discovery Web Application."""

import tempfile
import traceback
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from owlready2 import (  # type: ignore[import-untyped]
    Ontology,
    default_world,
    destroy_entity,
    get_ontology,
    reasoning,
    sync_reasoner_pellet,
)

from interologdiscovery.convert_to_ontology import (
    create_individuals_from_homology_table,
    create_individuals_from_interaction_table,
)
from interologdiscovery.ontology import (
    Homology,
    Interaction,
    InteractionCharacteristics,
    Organism,
    Protein,
)
from interologdiscovery.string_homology_client import StringHomologyClient
from interologdiscovery.string_network_client import StringNetworkClient

reasoning.JAVA_MEMORY = 8000

APP_CREATED_CLASSES = (
    Protein,
    Interaction,
    InteractionCharacteristics,
    Homology,
    Organism,
)
SESSION_RESULT_KEYS = (
    "first_taxon_id",
    "second_taxon_id",
    "network_first",
    "network_second",
    "homology_first2second",
    "homology_second2first",
    "ontology",
    "inference",
)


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
        """Get the protein interaction network for the given organism and protein."""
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
        """Get the homology information for the proteins in the given network from one organism to another."""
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

    @staticmethod
    def save_table_as_csv(session_key: str, table_directory: Path) -> str:
        csv_path = table_directory / f"{session_key}.csv"
        st.session_state[session_key].to_csv(csv_path, index=False)
        return str(csv_path)

    def build_ontology(self) -> Ontology:
        """Build the ontology from the retrieved networks and homology data."""
        taxon_id_first = self.to_taxon_id(self.first_organism)
        taxon_id_second = self.to_taxon_id(self.second_organism)
        with tempfile.TemporaryDirectory() as temporary_directory:
            table_directory = Path(temporary_directory)
            network_first_path = self.save_table_as_csv(
                "network_first", table_directory
            )
            network_second_path = self.save_table_as_csv(
                "network_second", table_directory
            )
            homology_first2second_path = self.save_table_as_csv(
                "homology_first2second", table_directory
            )
            homology_second2first_path = self.save_table_as_csv(
                "homology_second2first", table_directory
            )
            self.protein_ontology = create_individuals_from_interaction_table(
                network_first_path, taxon_id_first, self.protein_ontology
            )
            self.protein_ontology = create_individuals_from_interaction_table(
                network_second_path, taxon_id_second, self.protein_ontology
            )
            self.protein_ontology = create_individuals_from_homology_table(
                homology_first2second_path, self.protein_ontology
            )
            self.protein_ontology = create_individuals_from_homology_table(
                homology_second2first_path, self.protein_ontology
            )
        st.success("Ontology built successfully.")
        return self.protein_ontology

    def run_reasoner(self) -> Ontology:
        """Execute the reasoning process on the ontology and return the inferred ontology."""
        with self.protein_ontology:
            sync_reasoner_pellet(
                infer_property_values=True, infer_data_property_values=True, debug=2
            )
        return self.protein_ontology

    def render_inputs(self) -> None:
        """Create input fields for the user to specify organisms, central proteins, and maximum interactors."""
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
        """Create buttons for each task and handle their click events."""
        button1, button2, button3, button4 = st.columns(4)

        if button1.button("Retrieve Network"):
            try:
                self.save_results(task_name="retrieve_network")
            except Exception as e:
                traceback.print_exc()
                st.error(f"Retrieve network failed: {type(e).__name__}")
            st.success("Network retrieved successfully.")

        if button2.button("Build Ontology"):
            try:
                self.save_results(task_name="build_ontology")
            except Exception as e:
                traceback.print_exc()
                st.error(f"Build ontology failed: {type(e).__name__}")
            st.success("Ontology built successfully.")

        if button3.button("Run Reasoner"):
            try:
                self.save_results(task_name="run_reasoner")
            except Exception as e:
                traceback.print_exc()
                st.error(f"Run reasoner failed: {type(e).__name__}")
            st.success("Reasoner run successfully.")

        if button4.button("Clear All"):
            try:
                self.clear_all()
            except Exception as e:
                traceback.print_exc()
                st.error(f"Clear all failed: {type(e).__name__}")
            st.success("All data cleared successfully.")

    def get_results(self) -> Any:
        """Run the SPARQL query to get the results of the reasoning process."""
        with open("./networks/inconsistency_query.rq", "r") as query_file:
            inconsistency_query = query_file.read()
        rows = default_world.sparql(inconsistency_query)
        return rows

    @staticmethod
    def entity_label(entity: Any) -> str:
        """Return the label of an entity if it has one, otherwise return its string representation."""
        return entity.name if hasattr(entity, "name") else str(entity)

    def render_results(self) -> None:
        """Show the results of the reasoning process in a user-friendly format."""
        st.divider()
        result_box_left, result_box_right = st.columns(2)
        results = list(self.get_results())

        with result_box_left.container(border=True):
            st.subheader(f"Original Protein Interactions - {self.first_organism}")
            for result_row in results:
                name_first = self.entity_label(result_row[0])
                name_second = self.entity_label(result_row[1])
                st.write(
                    f"{name_first} -> {name_second}\n{result_row[2]} with confidence score {result_row[3]}"
                )
        with result_box_right.container(border=True):
            st.subheader(f"Homolog Protein Interactions - {self.second_organism}")
            for result_row in results:
                name_first = self.entity_label(result_row[4])
                name_second = self.entity_label(result_row[5])
                st.write(
                    f"{name_first} -> {name_second}\n{result_row[6]} with confidence score {result_row[7]}"
                )

    def clear_all(self) -> None:
        """Remove everything built so far, so the next network starts from the empty template."""
        for all_different in list(self.protein_ontology.different_individuals()):
            all_different.destroy()
        for ontology_class in APP_CREATED_CLASSES:
            for individual in list(ontology_class.instances()):
                destroy_entity(individual)
        for session_key in SESSION_RESULT_KEYS:
            st.session_state.pop(session_key, None)

    def run(self) -> None:
        """Start the Streamlit application."""
        st.set_page_config(layout="wide")
        st.title(
            "Protein Interaction Discovery Through Ontological Reasoning of Interologs"
        )
        self.render_inputs()
        self.render_buttons()
        self.render_results()


if __name__ == "__main__":
    InterologDiscoveryWebPage().run()
