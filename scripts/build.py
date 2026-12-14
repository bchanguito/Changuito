"""Descarga la base oficial SEPA (Precios Claros) y genera los datos de la app.
Uso: python scripts/build.py site/data
"""
import csv,glob,io,json,math,os,re,statistics,sys,unicodedata,urllib.request,zipfile,collections,tempfile,datetime
csv.field_size_limit(10**8)
OUT=sys.argv[1] if len(sys.argv)>1 else 'site/data'
os.makedirs(OUT,exist_ok=True)
# Zona que cubre la app: AMBA (CABA y Gran Buenos Aires)
LAT=(-35.2,-34.2);LON=(-59.2,-57.8)

def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Changuito/1.0 (github.com/bchanguito/Changuito)'})
    return urllib.request.urlopen(req,timeout=600)

zp=os.environ.get('SEPA_ZIP');fecha=os.environ.get('SEPA_FECHA','')
if not zp:
    meta=json.load(get('https://datos.produccion.gob.ar/api/3/action/package_show?id=sepa-precios'))
    res=[r for r in meta['result']['resources'] if r['url'].endswith('.zip')]
    res.sort(key=lambda r:r.get('last_modified') or r.get('created') or '',reverse=True)
    url=res[0]['url'];fecha=(res[0].get('last_modified') or '')[:10]
    print('Descargando',url)
    tmp=tempfile.mkdtemp()
    zp=os.path.join(tmp,'sepa.zip')
    with get(url) as r,open(zp,'wb') as f:
        while True:
            b=r.read(1<<20)
            if not b:break
            f.write(b)
outer=zipfile.ZipFile(zp)

def tablas():
    """Recorre cada comercio del zip (zips anidados) y devuelve sus 3 tablas."""
    for n in outer.namelist():
        if not n.endswith('.zip'):continue
        try:inner=zipfile.ZipFile(io.BytesIO(outer.read(n)))
        except zipfile.BadZipFile:continue
        files={os.path.basename(x):x for x in inner.namelist()}
        if not {'comercio.csv','sucursales.csv','productos.csv'}<=set(files):continue
        yield {k:(lambda k=k:io.TextIOWrapper(inner.open(files[k]),encoding='utf-8-sig',errors='replace')) for k in ('comercio.csv','sucursales.csv','productos.csv')}

NOMBRE={'Express':'Carrefour Express','Market':'Carrefour Market','Maxi':'Carrefour Maxi','Hipermercado Carrefour':'Carrefour Hiper','Supermercados DIA':'Día','COTO CICSA':'Coto','FARMACITY':'Farmacity','SIMPLICITY':'Simplicity','Changomas':'ChangoMás','HiperChangomas':'ChangoMás Hiper','SuperChangomas':'ChangoMás Super','DEHEZA S.A.I.C.F. e I.':'Deheza','Axion Energy':'Axion (estación)','Cooperativa Obrera Limitada de Consumo y Vivienda':'La Coope','La Anonima':'La Anónima'}
PROMO_CACHE={}
def promo_txt(t):
    """Resume la leyenda de la promo: tipo (2x1, 2da al 70%, 25% off) | cantidad mínima | hasta."""
    if t in PROMO_CACHE:return PROMO_CACHE[t]
    u=unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().lower()
    n=1;tipo=''
    m=re.search(r'\b([2-6])\s*x\s*([1-5])\b',u)
    if m and int(m.group(2))<int(m.group(1)):tipo=f'{m.group(1)}x{m.group(2)}';n=int(m.group(1))
    else:
        m=re.search(r'(2do|2da|segund[oa]|2 ?da|2 ?do)(?: unidad| unid\.?)? al (\d{1,3}) ?%',u)
        if m:tipo=f'2da al {m.group(2)}%';n=2
        else:
            m=re.search(r'llevando (\d)',u)
            if m:n=int(m.group(1))
            m2=re.search(r'(\d{1,2}) ?% (de )?(desc|off)',u)
            if m2:tipo=f'{m2.group(1)}% off'
    m=re.search(r'hasta (el )?(\d{1,2}/\d{1,2})',u) or re.search(r' al (\d{1,2}/\d{1,2})',u)
    hasta=m.group(m.lastindex) if m else ''
    if 'medio de pago' in u and 'cualquier' not in u:tipo=(tipo+' con medio de pago').strip()
    PROMO_CACHE[t]=r=f'{tipo or "Precio promocional"}|{n}|{hasta}'
    return r
ban={};S=[];suc={};prod={};price=collections.defaultdict(dict)
for t in tablas():
    for r in csv.DictReader(t['comercio.csv'](),delimiter='|'):
        if r.get('id_comercio','').isdigit():ban[(r['id_comercio'],r['id_bandera'])]=r.get('comercio_bandera_nombre','')
    loc=set()
    for r in csv.DictReader(t['sucursales.csv'](),delimiter='|'):
        try:la=float(r['sucursales_latitud']);lo=float(r['sucursales_longitud'])
        except:continue
        if not(LAT[0]<la<LAT[1] and LON[0]<lo<LON[1]):continue
        k=(r['id_comercio'],r['id_bandera'],r['id_sucursal'])
        if k in suc:continue
        b=ban.get(k[:2],'?')
        suc[k]=len(S);loc.add(k)
        S.append({'c':NOMBRE.get(b,b.title()),'n':r['sucursales_nombre'],'la':round(la,5),'lo':round(lo,5),'dir':((r.get('sucursales_calle') or '')+' '+(r.get('sucursales_numero') or '')).strip()+', '+(r.get('sucursales_localidad') or '')})
    if not loc:continue
    for r in csv.DictReader(t['productos.csv'](),delimiter='|'):
        i=suc.get((r.get('id_comercio'),r.get('id_bandera'),r.get('id_sucursal')))
        if i is None:continue
        try:p=float(r['productos_precio_lista'])
        except:continue
        if p<=0:continue
        e=r['id_producto']
        if e not in prod:prod[e]=(r['productos_descripcion'],r['productos_marca'])
        pr=p;ley=''
        for pk,lk in(('productos_precio_unitario_promo1','productos_leyenda_promo1'),('productos_precio_unitario_promo2','productos_leyenda_promo2')):
            try:
                q=float(r.get(pk) or 0)
                if 0<q<pr:pr=q;ley=promo_txt(r.get(lk) or '')
            except:pass
        price[e][i]=(round(p),round(pr),ley)
print(len(S),'sucursales,',len(prod),'productos')

chains=sorted(set(s['c'] for s in S));ci={c:i for i,c in enumerate(chains)}
nsuc=collections.Counter(s['c'] for s in S)
def N(t):return unicodedata.normalize('NFD',t).encode('ascii','ignore').decode().lower()
SEC=[
('Bebés',r'\bpanal|bebe|baby|toallitas humed|mamadera|chupete|leche infantil|nutrilon|vital ?[0-9]|nan '),
('Mascotas',r'\bperro|\bgato|mascota|piedras sanit|dog chow|cat chow|pedigree|whiskas|eukanuba|pro plan|sabrositos|dogui|gati\b'),
('Bebidas',r'monster|red bull|amargo|gancia|frizze|clerico|smart water|vermouth|cinzano|campari|aperol|\bbot .* (ml|lt|cc)\b.*(tinto|blanco|rosado)|tinto|gaseosa|\bagua\b|cerveza|\bvino\b|jugo|soda|fernet|aperitivo|whisky|vodka|\bgin\b|sidra|champagne|espumante|isoton|energiz|powerade|gatorade|speed|coca|pepsi|sprite|7 ?up|fanta|levite|aquarius|baggio|cepita|ades\b|licor|ron\b|tonica|malbec|cabernet'),
('Lácteos y frescos',r'qso|ricotta|leberwurst|tapa p/|pascualina|capeletti|capelettini|sorrentino|provo|feta|cheddar|leche|yog|queso|manteca|crema de leche|crema\b|dulce de leche|postre|flan|ricota|muzzarella|mozzarella|jamon|salame|fiambre|mortadela|salchich|huevo|tapas? (de )?(empanada|tarta|pascualina)|fideos frescos|ravioles|noquis|tapa de empan|margarina|leche cultivada|casancrem|untable|paleta coc|bondiola'),
('Carnes',r'\bcarne|picada|nalga|cuadril|asado|vacio|matambre|bife|lomo\b|peceto|pollo|pechuga|suprema|milanesa|hamburgues|cerdo|chorizo|morcilla|merluza|pescado|filet|atun fresco|pata muslo|alitas'),
('Frutas y verduras',r'\bpapa\b|papas? (negra|blanca|cepillada)|banana|manzana|naranja|mandarina|limon|pera\b|uva\b|tomate (redondo|perita|cherry)|cebolla|zanahoria|lechuga|zapallo|calabaza|anco|batata|zapallito|morron|pimiento|ajo\b|acelga|espinaca fresca|brocoli|frutilla|durazno fresco|palta|kiwi|pomelo|choclo fresco|verdura|fruta fresca|rucula|repollo|pepino|berenjena|apio|puerro|remolacha'),
('Congelados',r'cong\.|pre fritas|mc ?cain|congelad|helado|prefrit|bastones|patitas|nuggets|bocaditos|medallon|pizza|empanadas? congel|tarta congel|vegetales congel'),
('Panadería y galletitas',r'gall\.|gallet\.|oblea|past\.|pastillas|tic tac|alf\b|mix supremo|galletit|galleta|pan\b|pan lactal|lactal|bizcoch|tostada|budin|magdalena|alfajor|vainilla|bay biscuit|grisin|crackers|obleas|facturas|medialuna|prepizza|pan dulce|turron|chocolate|bombon|caramelo|chicle|golosin|confite|barra de cereal|turr'),
('Limpieza',r'autobrillo|mata moscas|ceramicol|esencia|arom ambiente|detergente|lavandina|limpiador|limpia|desinfect|jabon (en polvo|liquido para ropa|para ropa)|jabon liq.*ropa|suavizante|quitaman|esponja|virulana|trapo|rejilla|escoba|secador|bolsa(s)? (de )?residuo|residuo|insecticida|repelente|raid|fuyi|cif\b|mr musculo|magistral|ayudin|desengras|cera\b|lustramuebles|aromatizante|desodorante de ambiente|poett|glade|lysoform|pastillas? (para )?inodoro|destapa|guantes|perfumina|blanqueador|vanish|skip|ariel|ala (matic|liquido|polvo)|zorro|drive'),
('Perfumería e higiene',r'acond\.|shamp\.|\bsh\.|antitrans|\bdeo\b|p\.hig|toalla fem|protectores|\bob\b|cep\.dental|protect\.solar|cuchilla|shampoo|acondicion|jabon|desodorante|antitransp|pasta dental|crema dental|cepillo|enjuague|hilo dental|toallita|tampon|protector (diario|solar)|afeit|maquina de afeitar|gillette|crema (corporal|de manos|facial)|papel higien|panuelo|algodon|hisopo|maquillaje|esmalte|perfume|colonia|gel\b|tintura|coloracion|alcohol en gel|preservativ|talco|bano de crema'),
('Hogar y almacenamiento',r'tupper|hermetic|recipiente|contenedor|frasco|bolsas? (zip|hermet|freezer)|film|papel (de )?aluminio|aluminio|rollo de cocina|servillet|vaso|plato|cubiert|pila|lampara|led\b|vela|encendedor|fosforo|carbon|bolsa|mantel|sarten|olla|taza|jarra|fuente|bandeja|cuchillo|repasador|toalla|broche|perch|cinta|pegamento|termo|set matero|bombilla'),
('Almacén',r'fid\.|pure de|matecocido|endulzante|semola|cappuccino|nachos|coco rallado|polvo para hornear|fajitas|premezcla|pre mezcla|arroz|fideo|harina|aceite|azucar|yerba|cafe|\bte\b|mate cocido|cacao|sal\b|vinagre|mayonesa|ketchup|mostaza|salsa|pure de tomate|tomate triturado|tomate|lentej|poroto|garbanz|arveja|choclo|atun|caballa|sardina|durazno|anana|mermelada|miel|polenta|avena|cereal|copos|granola|caldo|sopa|condimento|especia|oregano|pimienta|aceituna|pickles|pasas|nuez|mani|almendra|semilla|levadura|polvo de hornear|gelatina|bizcochuelo|edulcorante|stevia|leche en polvo|snack|papas fritas|palitos|chizito|conserva|vegetal|ravioles secos|premezcla|rebozador|pan rallado|fecula|maicena|almidon|dulce de membrillo|batata en|dulce de batata'),
]
SECR=[(s,re.compile(r)) for s,r in SEC]
def cat(t):
    t=N(t)
    for s,r in SECR:
        if r.search(t):return s
    return 'Bazar, ropa y otros'
P=[]
for e,dd in price.items():
    if len(dd)<4:continue
    byc=collections.defaultdict(list)
    for i,v in dd.items():byc[S[i]['c']].append(v)
    offers=[]
    for c,l in byc.items():
        if len(l)<max(1,0.2*nsuc[c]):continue
        p=int(statistics.median(x[0] for x in l));pr=int(statistics.median(x[1] for x in l))
        o=[ci[c],p,pr if pr<p else 0]
        if pr<p:
            leys=collections.Counter(x[2] for x in l if x[2])
            if leys:o.append(leys.most_common(1)[0][0])
        offers.append(o)
    if not offers:continue
    desc=re.sub(r'\s+',' ',prod[e][0]).strip();marca=prod[e][1].strip().title()
    P.append([e,desc,marca,cat(desc+' '+marca),offers,len(dd)])
P.sort(key=lambda x:-x[5])
print(len(P),'productos en el catálogo')
meses=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
try:
    d=datetime.date.fromisoformat(fecha);fecha_txt=f'{d.day} de {meses[d.month-1]} de {d.year}'
except Exception:fecha_txt=fecha
json.dump({'fecha':fecha_txt,'cadenas':chains,'suc':[[ci[s['c']],s['n'][:40],s['la'],s['lo'],s['dir'][:60]] for s in S]},open(os.path.join(OUT,'sucursales.json'),'w'),ensure_ascii=False,separators=(',',':'))
with open(os.path.join(OUT,'productos.json'),'w') as f:
    f.write('[\n'+',\n'.join(json.dumps(p[:5],ensure_ascii=False,separators=(',',':')) for p in P)+'\n]')
print('Listo:',OUT)
