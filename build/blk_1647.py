import json,re
r=json.loads(open('th4.out').readline())['result']
css=r['css']; names=dict(r['namedStyleNames'])
def sides(prop,val,only=None):
    return ' '.join(f'border-{s}-{prop}: {val};' for s in ['top','right','bottom','left'])
def bsd(w='1pt',c='#B8B4AA',on=('top','right','bottom','left')):
    o=[]
    for s in ['top','right','bottom','left']:
        o.append(f'border-{s}-width: {w}; border-{s}-color: {c}; border-{s}-style: {"solid" if s in on else "none"};')
    return ' '.join(o)
rad=' '.join(f'border-{c}-radius: 8pt 8pt;' for c in ['top-left','top-right','bottom-left','bottom-right'])
new={}
def add(key,disp,body): new[key]=(disp,body)
add_css=[]
def S(sel,body): add_css.append(f'{sel}\n{{\n\t{body}\n}}\n')
def reg(k,d): names[k]=d
reg('ui_kit_card','UI Kit - Card'); S('shape.ui_kit_card:normal .self',f'background-image: none; background-color: #E3E0D8; border-image-source: none; {rad}')
reg('ui_kit_section_heading','UI Kit - Section Heading'); S('text_box.ui_kit_section_heading:normal .self','color: #1BACBB; font-size: 10pt; font-weight: bold;')
reg('ui_kit_field_label','UI Kit - Field Label'); S('text_box.ui_kit_field_label:normal .self','color: #3A3A3A; font-size: 10pt;')
for k,d in [('ui_kit_edit_box','UI Kit - Edit Box'),('ui_kit_note_box','UI Kit - Note Box')]:
    reg(k,d); S(f'edit_box.{k}:normal .self',f'background-image: none; background-color: #FFFFFF; border-image-source: none; {bsd()}')
    S(f'edit_box.{k}:focus .self',' '.join(f'border-{s}-color: #1BACBB;' for s in ['top','right','bottom','left']))
reg('ui_kit_header_title','UI Kit - Header Title'); S('edit_box.ui_kit_header_title:normal .self',f'background-image: none; background-color: transparent; border-image-source: none; {bsd(on=())} color: #FFFFFF; font-size: 20pt; font-weight: bold;')
reg('ui_kit_list_title','UI Kit - List Row Title'); S('edit_box.ui_kit_list_title:normal .self',f'background-image: none; background-color: transparent; border-image-source: none; {bsd(on=())} font-size: 11pt; font-weight: bold;')
reg('ui_kit_list_status','UI Kit - List Row Status'); S('edit_box.ui_kit_list_status:normal .self',f'background-image: none; background-color: transparent; border-image-source: none; {bsd(c="#E3E0D8",on=("bottom",))} font-size: 10pt; color: #777777;')
reg('ui_kit_row_button','UI Kit - Row Button')
for st in ['normal','hover','pressed']:
    S(f'button.ui_kit_row_button:{st} .self',f'background-image: none; background-color: {"transparent" if st=="normal" else "rgba(27,172,187,0.08)"}; border-image-source: none; {bsd(on=())}')
for k,d,src in [('ui_kit_button_primary','UI Kit - Button Primary','accent_button_1'),('ui_kit_button_secondary','UI Kit - Button Secondary','accent_button_2'),('ui_kit_button_destructive','UI Kit - Button Destructive','accent_button_3')]:
    reg(k,d)
    for st in ['normal','hover','pressed']:
        m=re.search(rf'button\.{src}:{st} \.self\s*\{{([^}}]*)\}}',css)
        if m: S(f'button.{k}:{st} .self',re.sub(r'\s+',' ',m.group(1)).strip())
reg('ui_kit_list_portal','UI Kit - List Portal')
S('portal.ui_kit_list_portal:normal .self',f'background-color: #FFFFFF; {bsd(c="#E3E0D8")}')
S('portal.ui_kit_list_portal:normal .row','background-color: #FFFFFF;')
S('portal.ui_kit_list_portal:normal .row_alt','background-color: #FFFFFF;')
S('portal.ui_kit_list_portal:normal .row_active','background-color: #D1F2F5;')
newcss=css.rstrip()+'\n\n'+'\n'.join(add_css)
ops=[{"op":"update:theme","name":"Sophisticated UI Kit","css":newcss,"namedStyleNames":names}]
open('t1.ndjson','w').write('\n'.join(json.dumps(o) for o in ops)+'\n')
open('t0.ndjson','w').write(json.dumps({"op":"duplicate:theme","name":"com.filemaker.theme.custom.2E12B2A7_C78A_4348_9C30_A6C6DACAF2E0","displayName":"Sophisticated UI Kit"})+'\n')