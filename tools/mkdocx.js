const fs=require('fs');const D=require('docx');
const {Document,Packer,Paragraph,TextRun,HeadingLevel,AlignmentType,Footer,Header,PageNumber,PageBreak,BorderStyle}=D;
const path=require('path');const S=path.join(__dirname,'..')+'/';const idx=JSON.parse(fs.readFileSync(S+'index.json'));
const F='mylotus';
const run=(t,o={})=>new TextRun({text:t,rightToLeft:true,font:{ascii:F,hAnsi:F,cs:F},size:o.size||32,sizeComplexScript:o.size||32,bold:o.bold,boldComplexScript:o.bold,color:o.color});
const para=(t,o={})=>new Paragraph({bidirectional:true,alignment:o.align===null?undefined:(o.align||AlignmentType.JUSTIFIED),spacing:{after:o.after??120,line:o.line||360},heading:o.heading,pageBreakBefore:o.pb,keepNext:o.keepNext,children:[run(t,o)]});
const DISC='تنبيه: هذه النصوص تفريغٌ لدروس الأستاذ السيد منير الخباز (دامت بركاته)، أُعدّت بجهدٍ شخصيٍّ مستقل لتيسير البحث والمراجعة، وليست صادرةً عن الأستاذ السيد (دامت بركاته) ولا عن أيّ جهةٍ رسمية. وهي عرضةٌ للخطأ والسهو في التفريغ والتصحيح، فالمرجع هو التسجيل الصوتي الأصلي، ولا يُنسب إلى الأستاذ السيد إلا ما ثبت بصوته.';
const head=l=>(l.n==null?'':'الدرس '+l.n)+(l.t?(l.n==null?'':' — ')+l.t:'');
fs.mkdirSync(S+'dl',{recursive:true});
(async()=>{for(const t of idx.topics){
  const P=JSON.parse(fs.readFileSync(S+'t/'+t.slug+'.json'));
  const ch=[para('فهرس دروس الأستاذ السيد منير الخباز (دامت بركاته)',{align:AlignmentType.CENTER,size:30,color:'1F6F73',after:600}),
    para(t.name,{align:AlignmentType.CENTER,size:64,bold:true,after:200}),
    para(`${t.section} · ${t.lessons.length} درساً`,{align:AlignmentType.CENTER,size:30,color:'5D6B69',after:1200}),
    para(DISC,{size:24,color:'5D6B69',after:200})];
  if(t.lessons.some(l=>l.o))ch.push(para('بعض دروس هذا الموضوع منشورة في القناة بصيغة PDF فقط، فاستُخرج نصها آلياً، وقد تقع فيها أخطاء في بعض الحروف والأرقام. وهي مؤشّرة بملاحظة تحت عنوانها.',{size:24,color:'5D6B69'}));
  t.lessons.forEach((l,i)=>{
    ch.push(para(head(l)||t.name,{heading:HeadingLevel.HEADING_1,align:null,pb:true,size:40,bold:true,color:'1F6F73',after:60,keepNext:true}));
    if(l.d)ch.push(para(l.d,{size:24,color:'5D6B69',align:null,after:240,keepNext:true}));
    if(l.o)ch.push(para('[نص مستخرج آلياً من ملف PDF — قد تقع فيه أخطاء]',{size:22,color:'9A6A2A',align:null,after:200}));
    for(const p of P[i])ch.push(para(p));
  });
  const doc=new Document({creator:'فهرس دروس الأستاذ السيد منير الخباز',title:t.name,
    styles:{default:{document:{run:{font:F,size:32}}},paragraphStyles:[{id:'Heading1',name:'Heading 1',basedOn:'Normal',next:'Normal',quickFormat:true,run:{font:F,size:40,bold:true,color:'1F6F73'},paragraph:{spacing:{before:0,after:60},keepNext:true,outlineLevel:0}}]},
    sections:[{properties:{page:{margin:{top:1300,bottom:1300,left:1300,right:1300}}},
      headers:{default:new Header({children:[new Paragraph({bidirectional:true,alignment:AlignmentType.CENTER,border:{bottom:{style:BorderStyle.SINGLE,size:4,color:'DBE5E4',space:4}},children:[run(t.name+' — دروس الأستاذ السيد منير الخباز (دامت بركاته)',{size:20,color:'5D6B69'})]})]})},
      footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({children:[PageNumber.CURRENT],size:20,color:'5D6B69'})]})]})},
      children:ch}]});
  fs.writeFileSync(S+'dl/'+t.slug+'.docx',await Packer.toBuffer(doc));console.log(t.slug,(fs.statSync(S+'dl/'+t.slug+'.docx').size/1e6).toFixed(1));
}})();
