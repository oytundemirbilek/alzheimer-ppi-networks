"""Module to define the ontology for protein interactions and homology."""

from typing import ClassVar

from owlready2 import (  # type: ignore[import-untyped]
    AllDisjoint,
    AsymmetricProperty,
    ConstrainedDatatype,
    DataProperty,
    FunctionalProperty,
    Imp,
    InverseFunctionalProperty,
    IrreflexiveProperty,
    ObjectProperty,
    SymmetricProperty,
    Thing,
    get_ontology,
)

protein_ontology = get_ontology("http://example.org/protein_homology_network.owl")

with protein_ontology:
    # ----------------------------------------
    # Classes
    # ----------------------------------------
    class Homology(Thing):
        pass

    class Interaction(Thing):
        pass

    class InteractionCharacteristics(Thing):
        pass

    class Organism(Thing):
        pass

    class Protein(Thing):
        pass

    # ----------------------------------------
    # Data properties
    # ----------------------------------------
    class InteractionType(DataProperty, FunctionalProperty):
        domain: ClassVar = [InteractionCharacteristics]
        range: ClassVar = [str]

    class ConfidenceScore(DataProperty, FunctionalProperty):
        domain: ClassVar = [InteractionCharacteristics]
        range: ClassVar = [
            ConstrainedDatatype(float, min_inclusive=0.0, max_inclusive=1.0)
        ]

    class Bitscore(DataProperty, FunctionalProperty):
        range: ClassVar = [float]

    # ----------------------------------------
    # Object properties
    # ----------------------------------------
    # Inverse properties are defined to allow reasoning in both directions.
    class hasHomologProtein(
        ObjectProperty,
        InverseFunctionalProperty,
        AsymmetricProperty,
        IrreflexiveProperty,
    ):
        pass

    class involvesProtein(
        ObjectProperty,
        AsymmetricProperty,
        IrreflexiveProperty,
    ):
        pass

    class hostsProtein(
        ObjectProperty,
        InverseFunctionalProperty,
        AsymmetricProperty,
        IrreflexiveProperty,
    ):
        pass

    class inHomology(ObjectProperty, AsymmetricProperty, IrreflexiveProperty):
        domain: ClassVar = [Protein]
        range: ClassVar = [Homology]
        inverse_property = hasHomologProtein

    class inInteraction(ObjectProperty, AsymmetricProperty, IrreflexiveProperty):
        domain: ClassVar = [Protein]
        range: ClassVar = [Interaction]
        inverse_property = involvesProtein

    class hasCharacteristics(ObjectProperty, AsymmetricProperty, IrreflexiveProperty):
        domain: ClassVar = [Interaction]
        range: ClassVar = [InteractionCharacteristics]

    class hostedBy(
        ObjectProperty, AsymmetricProperty, FunctionalProperty, IrreflexiveProperty
    ):
        domain: ClassVar = [Protein]
        range: ClassVar = [Organism]
        inverse_property = hostsProtein

    # ----------------------------------------
    # Inferred properties with additional rules for reasoner
    # ----------------------------------------
    class inconsistentInteraction(ObjectProperty):
        domain: ClassVar = [Protein]
        range: ClassVar = [Protein]

    class inferredInteraction(ObjectProperty, SymmetricProperty):
        domain: ClassVar = [Protein]
        range: ClassVar = [Protein]

    class isSimilarHomology(ObjectProperty, FunctionalProperty, SymmetricProperty):
        domain: ClassVar = [Protein]
        range: ClassVar = [Protein]

    # ----------------------------------------
    # Semantic rules for reasoning
    # ----------------------------------------
    inconsistent_interaction_rule = Imp()
    inconsistent_interaction_rule.set_as_rule(
        "Protein(?py), Protein(?pyi), DifferentFrom(?py, ?pyi), inferredInteraction(?py, ?pyi), "
        "Interaction(?iy), inInteraction(?py, ?iy), inInteraction(?pyi, ?iy), "
        "hasCharacteristics(?iy, ?cy), ConfidenceScore(?cy, ?confscore), lessThan(?confscore, 0.6) "
        "-> inconsistentInteraction(?py, ?pyi)"
    )

    inferred_interaction_rule = Imp()
    inferred_interaction_rule.set_as_rule(
        "Protein(?px), Protein(?py), Protein(?pxi), Protein(?pyi), "
        "DifferentFrom(?px, ?py), DifferentFrom(?px, ?pyi), DifferentFrom(?pxi, ?py), "
        "DifferentFrom(?px, ?pxi), DifferentFrom(?pyi, ?py), DifferentFrom(?pxi, ?pyi), "
        "isSimilarHomology(?px, ?py), isSimilarHomology(?pxi, ?pyi), "
        "Interaction(?ix), inInteraction(?px, ?ix), inInteraction(?pxi, ?ix), "
        "hasCharacteristics(?ix, ?cx), ConfidenceScore(?cx, ?confscore), greaterThanOrEqual(?confscore, 0.9) "
        "-> inferredInteraction(?py, ?pyi)"
    )

    similar_homology_rule = Imp()
    similar_homology_rule.set_as_rule(
        "Protein(?px), Protein(?py), DifferentFrom(?px, ?py), "
        "Homology(?h), inHomology(?px, ?h), inHomology(?py, ?h), "
        "Bitscore(?h, ?bitscore), greaterThanOrEqual(?bitscore, 50.0) "
        "-> isSimilarHomology(?px, ?py)"
    )


AllDisjoint([Homology, Interaction, InteractionCharacteristics, Organism, Protein])


if __name__ == "__main__":
    # from owlready2 import AllDifferent, sync_reasoner_pellet

    # Define a simple example ontology with two organisms, two proteins, and their homology and interaction relationships.
    with protein_ontology:
        # First save the template ontology to a file before creating individuals.
        protein_ontology.save(
            file="./networks/ppi_ontology_template.owl", format="rdfxml"
        )

    #     human = Organism("Human")
    #     mouse = Organism("Mouse")

    #     app_human = Protein("APP")
    #     bace1_human = Protein("BACE1")
    #     app_mouse = Protein("App")
    #     bace1_mouse = Protein("Bace1")

    #     app_homology = Homology("APP-App_Homology")
    #     bace1_homology = Homology("BACE1-Bace1_Homology")

    #     app_bace1_interaction_human = Interaction("APP-BACE1_Interaction")
    #     app_bace1_interaction_mouse = Interaction("App-Bace1_Interaction")

    #     app_bace1_characteristics_human = InteractionCharacteristics(
    #         "APP-BACE1_Interaction_Characteristics"
    #     )
    #     app_bace1_characteristics_mouse = InteractionCharacteristics(
    #         "App-Bace1_Interaction_Characteristics"
    #     )

    #     app_human.hostedBy = human
    #     app_human.inHomology = [app_homology]
    #     app_human.inInteraction = [app_bace1_interaction_human]

    #     bace1_human.hostedBy = human
    #     bace1_human.inHomology = [bace1_homology]
    #     bace1_human.inInteraction = [app_bace1_interaction_human]

    #     app_mouse.hostedBy = mouse
    #     app_mouse.inHomology = [app_homology]
    #     app_mouse.inInteraction = [app_bace1_interaction_mouse]

    #     bace1_mouse.hostedBy = mouse
    #     bace1_mouse.inHomology = [bace1_homology]
    #     bace1_mouse.inInteraction = [app_bace1_interaction_mouse]

    #     app_homology.Bitscore = 0.9
    #     bace1_homology.Bitscore = 0.9

    #     app_bace1_interaction_human.hasCharacteristics = [
    #         app_bace1_characteristics_human
    #     ]
    #     app_bace1_interaction_mouse.hasCharacteristics = [
    #         app_bace1_characteristics_mouse
    #     ]

    #     app_bace1_characteristics_human.InteractionType = "pos"
    #     app_bace1_characteristics_human.ConfidenceScore = 0.5
    #     app_bace1_characteristics_mouse.InteractionType = "pos"
    #     app_bace1_characteristics_mouse.ConfidenceScore = 0.95

    # AllDifferent(list(protein_ontology.individuals()))

    # with protein_ontology:
    #     sync_reasoner_pellet(
    #         infer_property_values=True, infer_data_property_values=True, debug=2
    #     )

    #     print("Inferred interactions:")
    #     for protein in protein_ontology.search(type=Protein):
    #         print(f"Protein: {protein.name}")
    #         if protein.inferredInteraction:
    #             print("     Inferred interactions: ", protein.inferredInteraction)
    #         else:
    #             print("     No inferred interactions.")

    #         if protein.inconsistentInteraction:
    #             print(
    #                 "     Inconsistent interactions: ", protein.inconsistentInteraction
    #             )

    #         if protein.isSimilarHomology:
    #             print("     Similar homology: ", protein.isSimilarHomology)
