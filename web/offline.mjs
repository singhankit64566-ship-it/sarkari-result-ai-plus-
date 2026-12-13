import { build } from "esbuild";
import fs from "node:fs";
const data = JSON.parse(fs.readFileSync(0, "utf8"));
if (!data.demo) throw Error("Practice mode only");
const result = await build({
  stdin: {
    contents: `
 import {createRoot} from 'react-dom/client'
 import Portal from './app/portal'
 import Layout from './app/layout'
 import {stages,route} from './app/data'
 const data=${JSON.stringify(data)}
 const root=createRoot(document)
 function show(){
 const path=location.hash.slice(1)||'/'
 const exam=data.items.find(g=>'/exam/'+g[0].slug===path)
 const page=['Calendar','Saved','Dashboard','Search','State','Qualification','About','Terms','Disclaimer','Privacy','Contact','SSC','BPSC',...stages].find(s=>route(s)===path)||(exam?'Exam':'Home')
 root.render(<Layout key={path}><title>SarkariPulse AI · Practice preview</title><style>{STYLE}</style><Portal page={page} data={data} exam={exam}/></Layout>)
 window.scrollTo(0,0)
 }
 document.addEventListener('click',e=>{const a=e.target.closest('a');const path=a?.getAttribute('href');if(path?.startsWith('/')){e.preventDefault();location.hash=path}})
 window.onhashchange=show
 show()`,
    loader: "tsx",
    resolveDir: process.cwd(),
  },
  jsx: "automatic",
  bundle: true,
  write: false,
  minify: true,
  loader: { ".css": "empty" },
  define: {
    "process.env.NODE_ENV": '"production"',
    "process.env.SITE_URL": '""',
    STYLE: JSON.stringify(
      fs
        .readFileSync("app/style.css", "utf8")
        .replace(
          "/gate.svg",
          "data:image/svg+xml;base64," +
            fs.readFileSync("public/gate.svg", "base64"),
        ) + 'a[href="/admin"]{display:none}',
    ),
  },
});
fs.writeFileSync(
  "../SarkariPulse-Preview.html",
  '<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8"></head><body><script>' +
    result.outputFiles[0].text.replaceAll("</script", "<\\/script") +
    "</script></body></html>",
);
for(const name of ['react','react-dom','scheduler','lucide-react']){
const notice=fs.readFileSync('node_modules/'+name+'/LICENSE','utf8')
fs.appendFileSync('../SarkariPulse-Preview.html','\n<!-- '+name+'\n'+notice.replaceAll('-->','-- >')+' -->')
}
