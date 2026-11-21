import pandas as pd


df_human = pd.read_csv("./uniprot_human.csv")
df_mouse = pd.read_csv("./uniprot_mouse.csv")
df_orthologs_human_to_mouse = pd.read_csv("./orthology_human_to_mouse.csv")

df_orthologs_human_to_mouse["protein_id"] = df_orthologs_human_to_mouse["protein"].str.rsplit("/", n=1, expand=True)[1]
df_orthologs_human_to_mouse["mouse_protein_id"] = df_orthologs_human_to_mouse["mouse_protein"].str.rsplit("/", n=1, expand=True)[1]

print(df_orthologs_human_to_mouse)
new_prot = list(set(df_orthologs_human_to_mouse["mouse_protein_id"]).difference(set(df_mouse["Entry"])))
old_prot = list(set(df_mouse["Entry"]).difference(set(df_orthologs_human_to_mouse["mouse_protein_id"])))
orthologs_found = list(set(df_mouse["Entry"]).intersection(set(df_orthologs_human_to_mouse["mouse_protein_id"])))


df_merged_inner = df_mouse.merge(df_orthologs_human_to_mouse, how="inner", left_on="Entry", right_on="mouse_protein_id")
df_merged_outer = df_mouse.merge(df_orthologs_human_to_mouse, how="outer", left_on="Entry", right_on="mouse_protein_id")

# new_prot.sort()
# old_prot.sort()
# orthologs_found.sort()

# print(len(new_prot))
# print(len(old_prot))
# print(len(orthologs_found))

print(df_merged_inner)
print(df_merged_outer)

df_merged_outer.to_csv("orthology_all.csv", index=False)


