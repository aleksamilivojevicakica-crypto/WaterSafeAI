"""Build static runtime data and a self-contained offline HTML demo."""
from pathlib import Path
root=Path(__file__).parent
p=root/'site'/'assets'
(p/'bundle.js').write_text('window.WaterData='+ (p/'dataset.json').read_text()+';\nwindow.WaterMap='+ (p/'states.json').read_text()+';\n')
s=(root/'site'/'index.html').read_text()
s=s.replace('<link rel="stylesheet" href="assets/style.css">','<style>\n'+(p/'style.css').read_text()+'\n</style>')
for name in ['bundle.js','model.js','app.js']:
    source=(p/name).read_text().replace('</script','<\\/script')
    s=s.replace(f'<script src="assets/{name}"></script>',f'<script>\n{source}\n</script>')
(root/'WaterSafeAI.html').write_text(s)
print('Built standalone HTML:',(root/'WaterSafeAI.html').stat().st_size,'bytes')
