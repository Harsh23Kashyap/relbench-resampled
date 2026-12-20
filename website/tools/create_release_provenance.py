"""Generate provenance for the reviewed public-copy path substitutions only."""
from pathlib import Path
import hashlib
import json
import sys

pkg=Path(sys.argv[1]).resolve()
public=pkg/'PUBLIC_RELEASE'
records={}
for f in sorted(public.rglob('*')):
    if not f.is_file():
        continue
    rel=f.relative_to(public).as_posix()
    original=pkg/rel
    if rel in ('MANIFEST.sha256','SOURCE_RELEASE_NOTES.md','RELEASE_COPY_PROVENANCE.json') or not original.is_file():
        continue
    if f.read_bytes()!=original.read_bytes():
        records[rel]={'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'release_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
withheld={}
for validation in (pkg/'results').glob('*-validation.json'):
    for rel,expected in json.loads(validation.read_text()).get('inputs',{}).items():
        if rel.startswith('results/receipts/') and rel.endswith('.json.gz') and '..' not in Path(rel).parts and not (public/rel).exists():
            original=pkg/rel
            assert original.is_file(),rel
            assert hashlib.sha256(original.read_bytes()).hexdigest()==expected,rel
            withheld[rel]={'original_sha256':expected,'reason':'execution-receipt-workstation-paths'}
record={'schema':1,'scope':'publication-path-redaction','notice':'These hashes describe publication copies. They do not certify the original protocol seal. Original validation input hashes remain unchanged. Listed private execution receipts are not revalidated by the public website projection.','files':records,'withheld_inputs':withheld}
(public/'RELEASE_COPY_PROVENANCE.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
sys.path.insert(0,str(pkg.parents[1]/'toolkit'))
from prt.integrity import write_manifest
write_manifest(str(public))
print(f'{len(records)} publication-copy hash pairs recorded; release manifest regenerated')
