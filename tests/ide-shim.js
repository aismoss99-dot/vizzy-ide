
const {execFileSync}=require('child_process');
global.window={addEventListener(){}};
const PY_PARSE = `
import sys,json,xml.etree.ElementTree as ET
def conv(e):
    return {'tag':e.tag.split('}')[-1],'attrs':dict(e.attrib),'children':[conv(c) for c in e]}
try:
    root=ET.fromstring(sys.stdin.read())
    print(json.dumps({'ok':True,'root':conv(root)}))
except Exception as ex:
    print(json.dumps({'ok':False,'err':str(ex)}))
`;
class Elem{
  constructor(d){this.tag=d.tag;this.attrs=Object.assign({},d.attrs);this.children=(d.children||[]).map(c=>new Elem(c));}
  get tagName(){return this.tag;}
  get nodeType(){return 1;}
  get attributes(){return Object.entries(this.attrs).map(([name,value])=>({name,value}));}
  get childNodes(){return this.children;}
  get textContent(){return this.children.map(c=>c.textContent).join('');}
  setAttribute(k,v){this.attrs[k]=String(v);}
  removeAttribute(k){delete this.attrs[k];}
  hasAttribute(k){return Object.prototype.hasOwnProperty.call(this.attrs,k);}
}
function xmlEsc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
global.DOMParser=class{
  parseFromString(src){
    const r=JSON.parse(execFileSync('python3',['-c',PY_PARSE],{input:String(src),encoding:'utf8'}));
    if(!r.ok){const e=new Elem({tag:'parsererror',attrs:{},children:[]});return {documentElement:null,querySelector:s=>s==='parsererror'?e:null};}
    return {documentElement:new Elem(r.root),querySelector:()=>null,importNode:n=>n};
  }
};
global.XMLSerializer=class{
  serializeToString(root){
    const a=Object.entries(root.attrs).map(([k,v])=>' '+k+'="'+xmlEsc(v)+'"').join('');
    const kids=root.children.map(c=>this.serializeToString(c)).join('');
    return '<'+root.tag+a+(kids?'>'+kids+'</'+root.tag+'>':' />');
  }
};
