"""Create ontology individuals from a STRING protein interaction table."""

import csv

from owlready2 import AllDifferent, sync_reasoner_pellet

from interologdiscovery.ontology import (
    Homology,
    Interaction,
    InteractionCharacteristics,
    Organism,
    Protein,
    protein_ontology,
)

CONFIDENCE_SCORE_COLUMN: str = "functional_combined_score"
TAXON_NAMES: dict[str, str] = {"9606": "Human", "10090": "Mouse"}
MISSING_VALUES: set[str] = {"", "-"}


def create_individuals_from_interaction_table(table_path: str) -> None:
    """Create ontology individuals from a STRING protein interaction table."""
    with open(table_path, newline="") as table_file:
        interaction_rows: list[dict[str, str]] = list(csv.DictReader(table_file))

    with protein_ontology:
        for row in interaction_rows:
            print(row)
            taxon_id: str = row["ncbiTaxonId"]
            organism: Organism = Organism(
                TAXON_NAMES.get(taxon_id, f"Taxon_{taxon_id}")
            )

            protein_a: Protein = Protein(row["preferredName_A"])
            protein_b: Protein = Protein(row["preferredName_B"])
            protein_a.hostedBy = organism
            protein_b.hostedBy = organism

            interaction_name: str = f"{protein_a.name}-{protein_b.name}_Interaction"
            interaction: Interaction = Interaction(interaction_name)
            protein_a.inInteraction.append(interaction)
            protein_b.inInteraction.append(interaction)

            characteristics: InteractionCharacteristics = InteractionCharacteristics(
                f"{interaction_name}_Characteristics"
            )
            interaction.hasCharacteristics = [characteristics]

            if row["sign"] not in MISSING_VALUES:
                characteristics.InteractionType = row["sign"]
            if row[CONFIDENCE_SCORE_COLUMN] not in MISSING_VALUES:
                characteristics.ConfidenceScore = row[CONFIDENCE_SCORE_COLUMN]
        AllDifferent(list(protein_ontology.individuals()))


def create_individuals_from_homology_table(table_path: str) -> None:
    """Create ontology individuals from a STRING protein homology table."""
    with open(table_path, newline="") as table_file:
        homology_rows: list[dict[str, str]] = list(csv.DictReader(table_file))

    with protein_ontology:
        for row in homology_rows:
            taxon_id_a: str = row["ncbiTaxonId_A"]
            taxon_id_b: str = row["ncbiTaxonId_B"]
            organism_a: Organism = Organism(
                TAXON_NAMES.get(taxon_id_a, f"Taxon_{taxon_id_a}")
            )
            organism_b: Organism = Organism(
                TAXON_NAMES.get(taxon_id_b, f"Taxon_{taxon_id_b}")
            )

            protein_a: Protein = Protein(row["stringId_A"])
            protein_b: Protein = Protein(row["stringId_B"])
            protein_a.hostedBy = organism_a
            protein_b.hostedBy = organism_b

            homology: Homology = Homology(f"{protein_a.name}-{protein_b.name}_Homology")
            protein_a.inHomology.append(homology)
            protein_b.inHomology.append(homology)

            homology.Bitscore = float(row["bitscore"])

        AllDifferent(list(protein_ontology.individuals()))


if __name__ == "__main__":
    create_individuals_from_interaction_table("./data/human_app_network.csv")
    create_individuals_from_homology_table("./data/human2mouse_homologs.csv")
    protein_ontology.save(
        file="./networks/ppi_ontology_human_mouse_app.owl", format="rdfxml"
    )

    with protein_ontology:
        sync_reasoner_pellet(
            infer_property_values=True, infer_data_property_values=True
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
