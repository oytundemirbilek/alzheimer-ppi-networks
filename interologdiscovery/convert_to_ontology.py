"""Create ontology individuals from a STRING protein interaction table."""

import csv
import warnings

from owlready2 import AllDifferent, Ontology, sync_reasoner_pellet  # type: ignore[import-untyped]

from interologdiscovery.ontology import (
    Homology,
    Interaction,
    InteractionCharacteristics,
    Organism,
    Protein,
)

CONFIDENCE_SCORE_COLUMN: str = "functional_combined_score"
MISSING_VALUES: set[str] = {"", "-"}


def create_individuals_from_interaction_table(
    table_path: str, organism_code: str, protein_ontology: Ontology
) -> Ontology:
    """Create ontology individuals from a STRING protein interaction table."""
    with open(table_path, newline="") as table_file:
        interaction_rows: list[dict[str, str]] = list(csv.DictReader(table_file))

    with protein_ontology:
        organism: Organism = Organism(organism_code)
        for row in interaction_rows:
            print(row)
            protein_a_id: str = row["stringId_A"]
            protein_b_id: str = row["stringId_B"]

            # Create protein individuals if they don't already exist in the ontology
            protein_a = protein_ontology[protein_a_id]
            if protein_a is None:
                protein_a = Protein(protein_a_id)
            protein_b = protein_ontology[protein_b_id]
            if protein_b is None:
                protein_b = Protein(protein_b_id)

            interaction_name: str = f"{protein_a_id}_{protein_b_id}_Interaction"
            # Do not create a new interaction individual if it already exists in the ontology
            if protein_ontology[interaction_name] is not None:
                warnings.warn(
                    f"Warning: Interaction {interaction_name} already exists in ontology. Skipping."
                )
                continue

            protein_a.hostedBy = organism
            protein_b.hostedBy = organism

            interaction: Interaction = Interaction(interaction_name)
            if protein_a.inInteraction is None:
                protein_a.inInteraction = []
            if protein_b.inInteraction is None:
                protein_b.inInteraction = []
            protein_a.inInteraction.append(interaction)
            protein_b.inInteraction.append(interaction)

            characteristics = []
            if row["physical_combined_score"] not in MISSING_VALUES:
                phys = InteractionCharacteristics(f"{interaction_name}_phys")
                phys.ConfidenceScore = float(row["physical_combined_score"])
                phys.InteractionType = "phys"
                characteristics.append(phys)
            if row["regulatory_combined_score"] not in MISSING_VALUES:
                reg = InteractionCharacteristics(f"{interaction_name}_reg")
                reg.ConfidenceScore = float(row["regulatory_combined_score"])
                if row["sign"] not in MISSING_VALUES:
                    reg.InteractionType = row["sign"] + "_reg"
                else:
                    reg.InteractionType = "?" + "reg"
                characteristics.append(reg)
            if row["functional_combined_score"] not in MISSING_VALUES:
                func = InteractionCharacteristics(f"{interaction_name}_func")
                func.ConfidenceScore = float(row["functional_combined_score"])
                func.InteractionType = "func"
                characteristics.append(func)

            interaction.hasCharacteristics = characteristics
        AllDifferent(list(protein_ontology.individuals()))

        return protein_ontology


def create_individuals_from_homology_table(
    table_path: str, protein_ontology: Ontology
) -> Ontology:
    """Create ontology individuals from a STRING protein homology table."""
    with open(table_path, newline="") as table_file:
        homology_rows: list[dict[str, str]] = list(csv.DictReader(table_file))

    with protein_ontology:
        for row in homology_rows:
            # Create homology individuals and link them to existing protein individuals
            protein_a_id: str = row["stringId_A"]
            protein_b_id: str = row["stringId_B"]
            existing_protein_a = protein_ontology[protein_a_id]
            existing_protein_b = protein_ontology[protein_b_id]
            # Protein individuals should already exist in the ontology, so we can skip creating new ones if they are not found
            if existing_protein_a is None or existing_protein_b is None:
                warnings.warn(
                    f"Warning: Protein {protein_a_id} or {protein_b_id} not found in ontology. Skipping homology."
                )
                continue

            existing_organism_a = protein_ontology[row["ncbiTaxonId_A"]]
            existing_organism_b = protein_ontology[row["ncbiTaxonId_B"]]
            homology_name = f"{protein_a_id}_{protein_b_id}_Homology"
            homology_name_inverse = f"{protein_b_id}_{protein_a_id}_Homology"
            # Do not create a new homology individual if it already exists in the ontology
            existing_homology = protein_ontology[homology_name]
            existing_homology_inverse = protein_ontology[homology_name_inverse]
            if existing_homology is None and existing_homology_inverse is None:
                homology = Homology(homology_name)
                existing_protein_a.hostedBy = existing_organism_a
                existing_protein_b.hostedBy = existing_organism_b
                existing_protein_a.inHomology.append(homology)
                existing_protein_b.inHomology.append(homology)

                homology.Bitscore = float(row["bitscore"])
                print(
                    "Added homology:",
                    homology.name,
                    "with bitscore:",
                    homology.Bitscore,
                )
            else:
                warnings.warn(
                    f"Warning: Homology {homology_name} already exists in ontology. Skipping."
                )
                continue

        AllDifferent(list(protein_ontology.individuals()))

        return protein_ontology


if __name__ == "__main__":
    from owlready2 import reasoning

    from interologdiscovery.ontology import protein_ontology

    reasoning.JAVA_MEMORY = 8000
    protein_ontology = create_individuals_from_interaction_table(
        "./data/human_app_network_mini.csv", "9606", protein_ontology
    )
    protein_ontology = create_individuals_from_interaction_table(
        "./data/mouse_app_network_mini.csv", "10090", protein_ontology
    )
    protein_ontology = create_individuals_from_homology_table(
        "./data/human2mouse_homologs.csv", protein_ontology
    )
    protein_ontology = create_individuals_from_homology_table(
        "./data/mouse2human_homologs.csv", protein_ontology
    )
    protein_ontology.save(
        file="./networks/ppi_ontology_human_mouse_app_mini.owl", format="rdfxml"
    )

    with protein_ontology:
        sync_reasoner_pellet(
            infer_property_values=True, infer_data_property_values=True, debug=2
        )

        print("Inferred interactions:")
        for protein in protein_ontology.search(type=Protein):
            print(f"Protein: {protein.name}")
            if protein.inferredInteraction:
                print("     Inferred interactions: ", protein.inferredInteraction)
            else:
                print("     No inferred interactions.")

            if protein.inconsistentInteraction:
                print(
                    "     Inconsistent interactions: ", protein.inconsistentInteraction
                )

            if protein.isSimilarHomology:
                print("     Similar homology: ", protein.isSimilarHomology)
