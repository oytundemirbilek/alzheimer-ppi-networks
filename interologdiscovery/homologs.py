from SPARQLWrapper import SPARQLWrapper, CSV
import pandas as pd
import io

def find_orthologs(source_species: str, target_species:str, protein_ids: list[str]) -> pd.DataFrame:
    values = " ".join(f"uniprot:{pid}" for pid in protein_ids)
    orthodb_sparql_query = """
    PREFIX :        <http://purl.orthodb.org/>
    PREFIX uniprot: <http://purl.uniprot.org/uniprot/>
    PREFIX up:      <http://purl.uniprot.org/core/>
    PREFIX taxon:   <http://purl.uniprot.org/taxonomy/>
    PREFIX odborg:  <http://purl.orthodb.org/odborganism/>
    PREFIX odbgene: <http://purl.orthodb.org/odbgene/>

    SELECT ?protein ?gene ?gene_name ?og ?og_name ?mouse_gene ?mouse_gene_name ?mouse_protein
    WHERE {
    # UniProt IDs
    
    """ + f"""VALUES ?protein {{ {values} }}""" + """

    # get human gene for each UniProt ID
    # 9606_1 universal organism code for human
    ?gene :xref [ :xrefResource ?protein ] .
    ?gene a :Gene .
    ?gene up:organism odborg:9606_1 .
    ?gene :name ?gene_name .

    # its orthologous group at the first common ancestor
    ?gene :memberOf ?og .
    ?og :ogBuiltAt ?clade .
    ?clade up:scientificName "Euarchontoglires" .
    ?og :name ?og_name .

    # members of that group, kept only if from mouse
    # 10090_1 universal organism code for mouse
    ?og :hasMember ?mouse_gene .
    ?mouse_gene up:organism odborg:10090_1 .
    ?mouse_gene :name ?mouse_gene_name .
    ?mouse_gene :xref [ :xrefResource ?mouse_protein ] .
    ?mouse_protein a :Uniprot .
    SERVICE <https://sparql.uniprot.org/sparql> {
      ?mouse_protein up:reviewed true .
    }
    }"""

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

df = pd.read_csv("./uniprot_human.csv")
protein_ids = df["Entry"].tolist()
orthodf = find_orthologs(source_species="human", target_species="mouse", protein_ids=protein_ids)
orthodf.to_csv("./orthology_human_to_mouse.csv", index=False)
 