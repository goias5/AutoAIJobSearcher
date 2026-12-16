from pathlib import Path
from functools import lru_cache
import threading
ROOT=Path(__file__).resolve().parent/'private/model'
lock=threading.Lock()

def available():
    return all((ROOT/f).exists() for f in ('tokenizer.json','model_quantized.onnx'))

@lru_cache(maxsize=1)
def load():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tok.enable_truncation(max_length=128)
    tok.enable_padding(pad_id=1,pad_token='<pad>')
    cfg=ort.SessionOptions()
    cfg.intra_op_num_threads=3
    return tok,ort.InferenceSession(str(ROOT/'model_quantized.onnx'),cfg,providers=['CPUExecutionProvider'])

@lru_cache(maxsize=1500)
def vector(s):
    import numpy as np
    tok,model=load()
    t=tok.encode(s)
    args={'input_ids':[t.ids],'attention_mask':[t.attention_mask],'token_type_ids':[t.type_ids]}
    m=model.run(None,{x.name:np.asarray(args[x.name],dtype='int64') for x in model.get_inputs()})[0][0]
    v=m.mean(axis=0) if m.ndim==2 else m
    return v/max(1e-9,np.linalg.norm(v))

def introduction(skills,focus,english,areas=()):
    """Use local embeddings to choose facts, never infer years, employers or levels."""
    chosen=skills[:60]
    if available() and focus.strip() and len(chosen)>1:
        with lock:
            target=vector(focus)
            chosen=sorted(chosen,key=lambda word:float(target@vector(word)),reverse=True)
    chosen=chosen[:4]
    connector=' and ' if english else ' e '
    items=connector.join([', '.join(chosen[:-1]),chosen[-1]]) if len(chosen)>1 else chosen[0]
    if not areas:
        return ("My skills include " if english else "Minhas competências incluem ")+items+"."
    translations={'Desenvolvimento de software':'software development','Suporte técnico':'technical support',
                  'Operações':'operations','Automação':'automation','Dados e IA':'data and AI',
                  'Segurança da informação':'information security','Testes e qualidade':'quality assurance',
                  'Produto e design':'product and design','Infraestrutura e redes':'infrastructure and networking'}
    selected=[translations.get(x,x) if english else x.lower().replace(' e ia',' e IA') for x in areas[:3]]
    roles=connector.join([', '.join(selected[:-1]),selected[-1]]) if len(selected)>1 else selected[0]
    if english:return f"I’m interested in roles in {roles}. My skills include {items}."
    return f"Busco oportunidades em {roles}. Entre minhas competências estão {items}." if len(chosen)>1 else f"Busco oportunidades em {roles} e tenho conhecimentos de {items}."

def rank(p,rows):
    with lock:
        target=vector(' '.join(p[x] for x in ('skills','summary','roles','categories','seniority','languages','workstyle'))[:2400])
        cv=p.get('cv_text','')[:12000]
        if cv:
            import numpy as np
            average=np.mean([vector(cv[i:i+420]) for i in range(0,len(cv),420)],axis=0)
            target=.6*target+.4*average
            target=target/max(1e-9,np.linalg.norm(target))
        return {j['key']:round(float(target@vector(j['title']+' '+j['location']+' '+j['description'][:2000]))*100) for j in rows}
