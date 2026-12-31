import zipfile,json,re
from pathlib import Path
base=Path(__file__).resolve().parent
api={d.name:re.findall(r'fn (\w+)\(',sorted(d.glob('*/main.nx'))[-1].read_text()) for d in sorted((base.parent/'registry').iterdir()) if d.is_dir()}
(base/'packages.json').write_text(json.dumps(api,indent=2))
with zipfile.ZipFile(base/'nexa-language.vsix','w',8) as z:
    for f in [*base.glob('*.json'),base/'extension.js']:
        if f.suffix=='.json':json.loads(f.read_text())
        z.write(f,'extension/'+f.name)
    z.writestr('[Content_Types].xml','''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="json" ContentType="application/json"/><Default Extension="js" ContentType="application/javascript"/><Default Extension="vsixmanifest" ContentType="text/xml"/></Types>''')
    z.writestr('extension.vsixmanifest','''<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011"><Metadata><Identity Language="en-US" Id="nexa-language" Version="1.0.0" Publisher="nexa-local"/><DisplayName>NEXA Language</DisplayName><Description xml:space="preserve">NEXA syntax and completion</Description><Categories>Programming Languages,Snippets</Categories><Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0"/><Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace"/></Properties></Metadata><Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation><Dependencies/><Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets></PackageManifest>''')
