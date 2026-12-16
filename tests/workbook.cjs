// Run against the real worksheet reader in Chromium without uploading merchant data.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
const fs=require('node:fs')
const source=fs.readFileSync('ui.js','utf8')
const reader=source.slice(source.indexOf('async function parseProductWorkbook'),source.indexOf('function importItems()'))
const samples=JSON.parse(execFileSync('python',['-c',`
import io,zipfile,json,base64
def sample(formula):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('xl/workbook.xml','<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/sharedStrings.xml','<sst><si><t>SKU</t></si><si><t>0012</t></si></sst>')
        z.writestr('xl/worksheets/sheet1.xml','<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="inlineStr"><is><t>Price</t></is></c></row><row r="3"><c r="A3" t="s"><v>1</v></c><c r="C3">'+formula+'<v>25</v></c></row></sheetData></worksheet>')
    return base64.b64encode(buf.getvalue()).decode()
print(json.dumps([sample(''),sample('<f>5*5</f>')]))
`]))
;(async()=>{
 const browser=await chromium.launch()
 try{
  const page=await browser.newPage()
  await page.addScriptTag({content:'function check(ok,message){if(!ok)throw Error(message)}\n'+reader})
  const read=value=>page.evaluate(data=>parseProductWorkbook(new File([Uint8Array.from(atob(data),c=>c.charCodeAt(0))],'stock.xlsx')),value)
  assert.deepEqual(await read(samples[0]),{columns:['SKU','','Price'],rows:[['0012','','25']],lineNumbers:[3]})
  await assert.rejects(read(samples[1]),/公式/)
  await assert.rejects(read(samples[0].slice(0,-32)),/XLSX/)
  console.log('PASS XLSX compressed shared and inline strings, sparse rows, formula rejection and truncation')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
