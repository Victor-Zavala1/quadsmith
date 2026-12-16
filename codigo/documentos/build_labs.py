import os

import docgen
from labs_content import ENC, LABS, PROY

OUT = r"D:\Master\Seminario de Inv\text to 3D retopo\Laboratorios"
os.makedirs(OUT, exist_ok=True)

for L in LABS:
    doc, w = docgen.nuevo_lab(L["n"], L["titulo"], PROY, L["objetivo"], ENC)
    w.bloques(L["bloques"])
    w.referencias()
    ruta = os.path.join(OUT, f"Laboratorio_{L['n']:02d}_{L['archivo']}.docx")
    doc.save(ruta)
    print(f"{os.path.basename(ruta)}  tablas={w.n_tab} figuras={w.n_fig} refs={len(w.usadas)}")
