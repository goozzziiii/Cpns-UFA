"""Produce an offline HTML copy without network/server requirements."""
import argparse,re,pathlib
p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--out',required=True);a=p.parse_args()
root=pathlib.Path(a.root);s=(root/'index.html').read_text()
s=s.replace('<link rel="stylesheet" href="assets/style.css">','<style>'+ (root/'assets/style.css').read_text()+'</style>')
def inline(m):
 text=(root/m[1]).read_text().replace('</script','<\\/script')
 return '<script>'+text+'</script>'
s=re.sub(r'<script src="([^"]+)"></script>',inline,s);pathlib.Path(a.out).write_text(s)
print('Built',a.out,pathlib.Path(a.out).stat().st_size,'bytes')
