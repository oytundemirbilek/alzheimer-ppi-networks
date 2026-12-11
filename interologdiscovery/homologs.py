from SPARQLWrapper import SPARQLWrapper, CSV
import pandas as pd
import io


def find_orthologs(
    source_species_id: str, target_species_id: str, protein_ids: list[str]
) -> pd.DataFrame:
    values = " ".join(f"uniprot:{pid}" for pid in protein_ids)
    orthodb_sparql_query = (
        """
    PREFIX odb:        <http://purl.orthodb.org/>
    PREFIX uniprot: <http://purl.uniprot.org/uniprot/>
    PREFIX up:      <http://purl.uniprot.org/core/>
    PREFIX taxon:   <http://purl.uniprot.org/taxonomy/>
    PREFIX odborg:  <http://purl.orthodb.org/odborganism/>
    PREFIX odbgene: <http://purl.orthodb.org/odbgene/>

    SELECT ?source_protein ?source_gene ?source_gene_name ?og ?og_name ?target_gene ?target_gene_name ?target_protein
    WHERE {
    # UniProt IDs
    
    """
        + f"""VALUES ?source_protein {{ {values} }}"""
        + """

    # get source gene for each UniProt ID
    ?source_gene odb:xref [ odb:xrefResource ?source_protein ] .
    ?source_gene a odb:Gene .
    ?source_gene up:organism odborg:"""
        + f"""{source_species_id}"""
        + """ .
    ?source_gene odb:name ?source_gene_name .

    # its orthologous group at the first common ancestor
    ?source_gene odb:memberOf ?og .
    ?og odb:ogBuiltAt ?clade .
    ?clade up:scientificName "Euarchontoglires" .
    ?og odb:name ?og_name .

    # members of that group, kept only if from target
    ?og odb:hasMember ?target_gene .
    ?target_gene up:organism odborg:"""
        + f"""{target_species_id}"""
        + """ .
    ?target_gene odb:name ?target_gene_name .
    ?target_gene odb:xref [ odb:xrefResource ?target_protein ] .
    ?target_protein a odb:Uniprot .
    SERVICE <https://sparql.uniprot.org/sparql> {
      ?target_protein up:reviewed true .
    }
    }"""
    )

    print(orthodb_sparql_query)

    sparql = SPARQLWrapper("https://sparql.orthodb.org/sparql")
    sparql.agent = "MyOrthoScript/1.0 (oytun.demirbilek@bogazici.edu.tr)"
    sparql.setReturnFormat(CSV)
    sparql.setTimeout(120)  # client-side timeout, in seconds

    sparql.setQuery(orthodb_sparql_query)

    results = sparql.queryAndConvert()
    df = pd.read_csv(io.BytesIO(results))
    print(df)
    return df


df = pd.read_csv("./data/uniprot_human.csv")
protein_ids = df["Entry"].tolist()
orthodf = find_orthologs(
    source_species_id="9606_1", target_species_id="10090_1", protein_ids=protein_ids
)
orthodf.to_csv("./orthology_human_to_mouse_1.csv", index=False)
