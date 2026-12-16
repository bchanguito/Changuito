"""Clasificador de productos SEPA en secciones de supermercado.

Primero mira la palabra con la que empieza la descripción (en SEPA casi siempre
dice qué es el producto). Si la primera palabra es una marca o una sigla, prueba
con la segunda y la tercera. Solo si no reconoce ninguna usa búsqueda por
palabras clave en todo el texto.
"""
import re
import unicodedata

BEB, MAS, BEBI, LAC, CAR, FRU, CON, PAN, LIM, PER, HOG, ALM, BAZ = (
    'Bebés', 'Mascotas', 'Bebidas', 'Lácteos y frescos', 'Carnes',
    'Frutas y verduras', 'Congelados', 'Panadería y galletitas', 'Limpieza',
    'Perfumería e higiene', 'Hogar y almacenamiento', 'Almacén',
    'Bazar, ropa y otros')


def N(t):
    return unicodedata.normalize('NFD', t).encode('ascii', 'ignore').decode().lower()


HEAD_TXT = {
    BEB: 'mamade panal panales pañal mamadera mamaderas chupete chupetes tetina sonajero babero nutrilon nidina nan vital '
         'mordillo bebe bebes',
    MAS: 'perro perros gato gatos mascota mascotas comedero bebedero piedras arena sanitaria dogchow catchow pedigree '
         'whiskas eukanuba sabrositos dogui gati excellent proplan collar correa rascador alim. pets dentastix',
    BEBI: 'americano terma fizz red_bull redbull anis moscato chardon tango_cabe cynar fernet campari spritz vino vinos vin gaseosa gaseosas agua aguas cerveza cervezas jugo jugos espumante espumantes champagne champana '
          'sidra whisky whiskey vodka gin ron fernet aperitivo amargo vermouth vermut licor licores tonica soda bebida '
          'bebidas energizante energizantes isotonica isotonico saborizada saborizadas gancia cinzano campari aperol '
          'malbec cabernet chardonnay syrah merlot torrontes coca pepsi sprite fanta levite cepita ades baggio aquarius '
          'powerade gatorade speed tequila cachaca grappa caipirinha coctel clericot frizze sangria jarabe '
          'cerv gaseos smart',
    LAC: 'cremaleche provola cremoso mascarpone queso_crema leche leches yogur yogurt yog yogures queso quesos qso ques muzzarella mozzarella mozarella provoleta ricota '
         'ricotta manteca margarina crema cremas postre postres flan flanes dulce huevo huevos jamon salame salamin '
         'mortadela fiambre fiambres salchicha salchichas salchichon leberwurst paleta bondiola panceta lomito queso '
         'ravioles raviolon sorrentinos capeletis capelettinis noquis canelones lasagna tapas tapa pascualina '
         'chocolatada casancrem finlandia cremon reggianito sardo cheddar brie gouda fontina provolone roquefort '
         'kefir untable pate picadillo matambre arrollado hummus pastas tallarines fideos_frescos '
         'masa',
    CAR: 'hot_dogs carne carnes asado bife bifes nalga cuadril cuadrada peceto lomo vacio matambrito tapa_de_asado entrana '
         'colita osobuco roast falda picada milanesa milanesas pollo pollos pechuga pechugas suprema supremas '
         'pata muslo alitas chorizo chorizos morcilla morcillas cerdo pechito costilla costillas carre solomillo '
         'merluza salmon pescado filet filete abadejo langostinos mariscos rinon higado mondongo chinchulines '
         'hamburguesa hamburguesas hamb nalga pernil cordero',
    FRU: 'ensalada moras portobello champinon champinones hongos_frescos papa batata cebolla cebollas zanahoria zanahorias lechuga tomate tomates zapallo zapallito calabaza anco '
         'manzana manzanas banana bananas naranja naranjas mandarina mandarinas limon limones pera peras uva uvas '
         'durazno frutilla frutillas palta paltas kiwi pomelo melon sandia anana morron pimiento ajo acelga espinaca '
         'brocoli coliflor repollo pepino berenjena berenjenas apio puerro remolacha rucula perejil albahaca '
         'cilantro verdeo champinones hongos choclo ciruela ciruelas arandanos arandano frambuesas cerezas '
         'mix_de_hojas hojas radicheta rabanito chaucha chauchas jengibre',
    CON: 'helado helados hela helad hel palito medallon medallones nuggets bocaditos bocadito patitas bastones '
         'prefritas prefritos pizza pizzas empanadas empanada tarta tartas congelado congelados formitas '
         'noisette rebozado rebozados mccain',
    PAN: 'past ciabatta sandwich sandwichs oreo bobones bomb bombon_surt bocaditos_chocolate superbolls regaliz huevitos rocklets bananita bananitas pan panes panificados galletitas galletita galletas galleta gall galle gallet alfajor alfajores alf budin '
         'budines bizcochuelo bizcochos bizcocho tostadas tostada tost tostaditas madalenas magdalenas vainillas '
         'grisines crackers obleas oblea facturas medialunas medialuna prepizza pionono pandulce turron turrones '
         'chocolate chocolates choc choco bombon bombones caramelos caramelo caram chicle chicles gomitas chupetin '
         'chupetines confites golosinas pastillas pastilla mogul rocklets tableta tabletas torta tortas donuts donut '
         'muffins brownie cookies pepas pastafrola chipa baguette lactal rosca huevo_de_pascua barrita barritas '
         'marroc bon_o_bon garrapinada garrapinadas merengue merengues colaciones',
    LIM: 'deter autobrillo canasta_liquida deterg desinf limpiador limpiadores limp limpia detergente detergentes lavandina lavandinas suavizante suav suavizantes '
         'quitamanchas esponja esponjas virulana trapo trapos rejilla rejillas pano panos escoba escobas escobillon '
         'escobilla escobillas secador mopa balde baldes insecticida insecticidas repelente raid fuyi cif ayudin '
         'desengrasante cera ceras lustramuebles aromatizante aromatizantes aromatizador aromatiz aromati aromat arom '
         'desinfectante desinfectantes destapa destapador perfumina blanqueador vanish skip ariel lavavajillas '
         'limpiavidrios guantes guante plumero franela microfibra sopapa hormiguicida cucarachicida mata '
         'difusor difusores esencia esencias sahumerio sahumerios sahum pino iniciador apresto lavarropas_liq '
         'cloro antihumedad quitasarro procenex odex mr poett glade lysoform harpic pinoluz',
    PER: 'mascara_p body_splash color_perm higienico aco des masc mascarilla_capilar sales_de_bano colgate oral_b listerine shampoo shampoos sha shamp sh acondicionador acondicionadores acond acondic acondicion jabon jabones jab '
         'desodorante desodorantes desod deo antitranspirante antitrans antitransp crema_dental dentifrico '
         'enjuague cepillo hilo_dental toallitas_femeninas tampones tampon protectores apositos afeitadora afeitar '
         'maquinita gillette prestobarba espuma_de_afeitar perfume perfumes colonia eau parfum fragancia '
         'maquillaje esmalte esmaltes quitaesmalte quitaesmaltes rimel delineador labial base_de_maquillaje '
         'coloracion tintura tinturas koleston mascarilla serum locion talco hisopos algodon '
         'preservativos preservativo preserv lubricante_intimo gel geles alcohol oleo balsamo emulsion fijador '
         'tratamiento ampolla protector bloqueador autobronceante depilatoria cera_depilatoria pomada '
         'panuelos panuelitos curitas bagovit capilatis peine planchita',
    HOG: 'tupper hermetico hermeticos herm recipiente recipientes contenedor contenedores frasco frascos film rollo '
         'servilleta servilletas vaso vasos plato platos taza tazas jarro jarros mug copa copas cubiertos cuchara '
         'cucharas cucharita tenedor cuchillo cuchillos sarten sartenes olla ollas cacerola cacerolas fuente fuentes '
         'bandeja bandejas asadera tartera budinera tortera molde moldes pizzera wok bowl bowls ensaladera cuenco '
         'jarra jarras botella botellas termo termos mate bombilla pava colador rallador espatula espumadera '
         'cucharon batidor exprimidor tabla tablas repasador repasadores mantel manteles individual individuales '
         'vela velas encendedor fosforos carbon pila pilas lampara lamparas led foco broche broches percha perchas '
         'cesto cestos canasto canastos organizador organizadores porta lunchera conservadora escurridor '
         'escurreplatos tender cinta cintas pegamento adhesivo papel_aluminio aluminio dispenser tarro tarros pote '
         'potes cafetera tostadora licuadora batidora microondas airfryer sandwichera pava_electrica plancha '
         'toallon toallones sabana sabanas almohada almohadas acolchado frazada manta cortina felpudo alfombra',
    ALM: 'resaltador_de mayo pre_mezcla premezcla canela laurel nuez_moscada curry curcuma paprika tomillo romero ajo_en_polvo especia jalea jaleas tirabuzon mostacholes cintitas spaghetti tallarin tallarines mostachol fusiles mono monos ditalini dedalitos municiones coditos tirabuzones lentejones fortisip ensure alfajorcitos mix_patagonico cono conos krachitos kesitas pringles lays doritos cheetos chizitos saladix maiz pochoclo cuadraditos discos_de_arroz galletas_de_arroz tostex aceitunas anana ananas duraznos_en_almibar arroz_con chia lino quinoa amaranto sales_minerales_cocina arroz fideos fideo fid harina harinas aceite aceites azucar yerba yerbas cafe te mate_cocido matecocido '
         'cacao sal vinagre aceto mayonesa ketchup mostaza salsa salsas pure tomate_triturado lentejas porotos '
         'poroto garbanzos arvejas atun caballa sardinas mermelada mermeladas merm miel polenta avena cereal cereales '
         'copos granola caldo caldos sopa sopas condimento condimentos especias oregano pimienta pimenton comino '
         'aji provenzal chimichurri adobo aceitunas aceituna pickles pasas nueces nuez mani almendras almendra '
         'castanas semillas levadura gelatina gelatinas edulcorante edulcorantes edulco endulzante stevia snack '
         'snacks chips nachos palitos chizitos conserva conservas rebozador pan_rallado fecula maicena almidon '
         'premezcla premezclas bicarbonato esencia_de_vainilla colorante polvo_para_hornear capsulas capsula '
         'cappuccino ramen risotto pesto aderezo aderezos mix_frutos frutos tostex mantequilla dulce_de_membrillo '
         'pochoclo pochoclos semola polvo sopa_instantanea coco palmitos tortillas pasta pastas saborizador',
    BAZ: 'lavarropas lavasecarropas celular horno procesadora chopper picador_manual pulverizador dosificador fertilizante fert sellador latex_pintura clarificador fluido liquido_direccion hg lb rem remera remeras hav havaianas short shorts pantalon pantalones jean jeans bermuda bermudas buzo '
         'buzos campera camperas camisa camisas vestido vestidos pijama pijamas boxer boxers bikini malla mallas '
         'medias media soquete soquetes zoquete calza calzas top musculosa body pollera blusa chaleco corpino '
         'vedetina ojota ojotas sandalia sandalias zapatilla zapatillas pantufla pantuflas zueco gorro gorra '
         'sombrero bolso mochila mochilas valija valijas cartera bandolera cartuchera juguete juguetes muneca munecas '
         'muneco peluche peluches pelota pelotas puzzle playset vehiculo vehiculos auto autos camion globo globos '
         'cuaderno cuadernos boligrafo marcador marcadores resaltador lapiz lapices crayones tempera pincel agenda '
         'regla carpeta celular cable cargador auricular auriculares parlante mouse teclado notebook tablet monitor '
         'smartwatch impresora pendrive silla sillas mesa mesas banqueta sillon colchon colchoneta reposera '
         'sombrilla carpa pileta salvavidas inflador bicicleta monopatin maceta macetas planta plantas tierra '
         'adorno adornos arbol guirnalda luces disfraz heladera lavarropas termotanque calefactor ventilador '
         'aspiradora neumatico cubierta lubricante bateria herramienta taladro alicate llave pinza lija masilla '
         'manguera bordeadora linterna estante estanteria espejo reloj portaretrato florero cortina_de_baño '
         'libro libros juego jgo jue jueg lanzador pistola burbujero slime',
}

HEAD = {}
for sec, txt in HEAD_TXT.items():
    for w in txt.split():
        HEAD.setdefault(w.replace('_', ' '), sec)

# Palabras que no dicen qué es el producto: se saltean y se mira la siguiente.
SKIP = set('set setx kit pack packx mix mini x combo caja c p b v la el de del con sin s nuevo nueva super extra '
           'check chk std sp om soul are aliada cocot vent ad myb org tw sprt sti cris cuch ele eye ciu syo pd duf '
           'th reina silver sparkle pick sc sand cont toy san sr pm nf lm simil esp ox wels pf af lic brc fanal '
           'mode coc riga cab alba tyl oosh co cas cry carol modax wbc profit prime primer rinde hello issue ts '
           'carrefour classic dia coto jumbo vea disco changomas cooperativa precio cuidado cuidados don '
           'bulnez nuestra cocina carniceria marca generico s d sin_marca tuky shio apper cher coleg lrp spd '
           'mf veritas cofler impeke coronet odex_ formagge la_serenisima'.split())


def especial(w, t):
    """Palabras iniciales ambiguas: decide según el resto del nombre."""
    if w in ('jabon', 'jabones', 'jab'):
        if re.search(r'polvo|e/?pvo|e/polvo|en pan|para ropa|p/ropa|ropa|matic|lavar|diluir|liq.*(ropa|zorro|ala|skip|ariel)|zorro|skip|ariel|drive|ace\b|ala\b|federal|blanco nieve|bio\b|baja espuma', t):
            return LIM
        return PER
    if w in ('crema', 'cremas', 'crem'):
        if re.search(r'de leche|batir|culinaria|uso culin|doble|chantilly|para cocinar|light.*(cc|ml)', t):
            return LAC
        if re.search(r'mani|avellana|cacao|untable|de arroz|de choclo|de verduras', t):
            return ALM
        if re.search(r'helad', t):
            return CON
        return PER
    if w in ('leche', 'leches'):
        if re.search(r'infantil|nan\b|nutrilon|nidina|vital|sancor bebe|bebe|lactantes|1 ?\+|etapa', t):
            return BEB
        if re.search(r'polvo', t):
            return ALM
        if re.search(r'corporal|limpieza|desmaquill|hidrat', t):
            return PER
        return LAC
    if w == 'dulce':
        if re.search(r'de leche|ddl', t):
            return LAC
        return ALM
    if w in ('agua', 'aguas'):
        if re.search(r'oxigenada|micelar|colonia|termal|de rosas|perfum', t):
            return PER
        if re.search(r'destilada|lavandina', t):
            return LIM
        return BEBI
    if w in ('papas', 'papa'):
        if re.search(r'frita|chips|pay|snack|tubo|lays|pringles|krachitos|kesitas|corte americano|acanalad|sabor|bolsa x ?\d+ ?g', t):
            if re.search(r'congel|prefrit|mc ?cain|noisette|bastones|bsa \d(\.\d)? ?kg', t):
                return CON
            return ALM
        if re.search(r'congel|prefrit|mc ?cain|noisette|bastones|rejilla|smiles|caritas', t):
            return CON
        if re.search(r'pure|copos|instant', t):
            return ALM
        return FRU
    if w in ('toalla', 'toallas', 'toall', 'toallitas', 'toallita'):
        if re.search(r'fem|higien|nocturn|ultra|siempre libre|kotex|always|lina\b|ladysoft|nosotras|alas|anatomic|diaria', t):
            return PER
        if re.search(r'humed|bebe|baby|wipes|pampers|huggies', t):
            return BEB
        if re.search(r'desinfect|multiuso|limpieza|lysoform|ayudin|piso', t):
            return LIM
        if re.search(r'desmaquill|facial|intim', t):
            return PER
        return HOG
    if w == 'papel':
        if re.search(r'higien|\bhig\b', t):
            return PER
        if re.search(r'aluminio|manteca|film|cocina|horno|parchment|encerado', t):
            return HOG
        return BAZ
    if w in ('barra', 'barras', 'barrita', 'barritas'):
        if re.search(r'cereal|proteica|granola|frutos|avena', t):
            return ALM
        if re.search(r'chocolate|choco', t):
            return PAN
        if re.search(r'cortina|bano|toallero|ducha|led|sonido', t):
            return BAZ
        return ALM
    if w in ('bolsa', 'bolsas'):
        if re.search(r'residuo|consorcio|basura|reforzad', t):
            return LIM
        if re.search(r'hermet|zip|freezer|cierre|vacio|alimentos|horno|sandwich|camiseta|arranque', t):
            return HOG
        if re.search(r'hielo', t):
            return CON
        if re.search(r'regalo|dormir|tela|playa|termica|compras|mandados|cartera', t):
            return BAZ
        return HOG
    if w in ('tapa', 'tapas'):
        if re.search(r'empanad|tarta|pascualina|copetin|hojaldr|criolla|rotisera|frita', t):
            return LAC
        return HOG
    if w in ('alimento', 'alimentos', 'alim', 'alim.'):
        if re.search(r'infantil|bebe|lactante', t):
            return BEB
        if re.search(r'perr|gat|dog|cat\b|mascota|cachorr|felin|canin|raza|pet|ave|pez|pajar|tortuga|roedor', t):
            return MAS
        return ALM
    if w in ('snack', 'snacks'):
        if re.search(r'perro|gato|mascota|dog|cat\b|zoo|dentastix|pedigree|huesito|pets', t):
            return MAS
        return ALM
    if w in ('pan', 'panes'):
        if re.search(r'rallado', t):
            return ALM
        if re.search(r'jabon', t):
            return LIM
        if re.search(r'congel|cong\.|precocido', t):
            return CON
        return PAN
    if w in ('protector', 'protectores', 'protec', 'protect', 'prot'):
        if re.search(r'solar|fps|diario|diarios|labial|always|carefree|lina|kotex|ladysoft|nosotras|dama|femenin', t):
            return PER
        if re.search(r'colchon|almohada|sabana|cama', t):
            return HOG
        if re.search(r'pantalla|celular|tablet|cable', t):
            return BAZ
        return PER
    if w in ('cepillo', 'cepillos'):
        if re.search(r'dent|dient|pelo|cabello|peine|kids|bambu|oral|colgate|pro ?interdental|unas|corporal|cejas|maquill', t):
            return PER
        if re.search(r'bbq|parrill|asador|llanta|auto|calzado|zapat|ropa|piso|inodoro|ropa|mango|limpi|baño|bano|botella|platos', t):
            return LIM
        return LIM
    if w in ('tableta', 'tabletas'):
        if re.search(r'lavavajilla|inodoro|lavarropa|cloro|limpi', t):
            return LIM
        return PAN
    if w in ('capsulas', 'capsula'):
        if re.search(r'lavarropa|ropa|detergente|lavavajilla|skip|ariel|ala\b', t):
            return LIM
        return ALM
    if w == 'polvo':
        if re.search(r'hornear|leudante|royal', t):
            return ALM
        if re.search(r'compacto|facial|maquill|translucido', t):
            return PER
        if re.search(r'jugo|bebida|sabor', t):
            return BEBI
        return ALM
    if w in ('pasta', 'pastas'):
        if re.search(r'dental|dient', t):
            return PER
        if re.search(r'frescas?|ravioles|sorrentinos|noquis|tallarin|canelon|lasagn', t):
            return LAC
        if re.search(r'pulir|muro|para pared|lustrar|limpia', t):
            return LIM
        return ALM
    if w in ('huevo', 'huevos'):
        if re.search(r'pascua|chocolate|kinder|sorpresa|choco', t):
            return PAN
        return LAC
    if w in ('aceite', 'aceites', 'aceit'):
        if re.search(r'corporal|bebe|baby|capilar|johnson|cabello|masaje|depil|pelo|hidratante|bronceador|argan|almendras dulces|rosa mosqueta', t):
            return PER
        if re.search(r'motor|lubric|5w|10w|15w|20w|2t\b|4t\b|cadena|maquina', t):
            return BAZ
        if re.search(r'difusor|aromat|esencial', t):
            return LIM
        return ALM
    if w in ('tomate', 'tomates'):
        if re.search(r'x ?kg|redondo|cherry|perita x|por kg|organico|fresco|hidropon|bandeja', t) and not re.search(r'lata|triturado|pure|perita en|conserva|tetra|extracto|seco|deshidrat|salsa', t):
            return FRU
        return ALM
    if w in ('mate',):
        if re.search(r'cocido', t):
            return ALM
        return HOG
    if w in ('gel', 'geles'):
        if re.search(r'limpiador|inodoro|lavavaj|lavarrop|ropa|desinfect|cloro|activo', t):
            return LIM
        return PER
    if w in ('alcohol',):
        return PER
    if w in ('lavandina', 'lavandinas'):
        return LIM
    if w == 'pure':
        return ALM
    if w in ('chocolate', 'chocolates', 'choc', 'choco'):
        if re.search(r'taza|en polvo|cacao amargo|cobertura|reposteria|para taza', t):
            return ALM
        return PAN
    if w in ('postre', 'postres'):
        if re.search(r'polvo|preparar|para preparar|exquisita|royal', t):
            return ALM
        return LAC
    if w in ('masa', 'masas'):
        if re.search(r'moldear|jugar|slime|play', t):
            return BAZ
        if re.search(r'pizza|tarta|empanad|hojaldr|fresca|pascualina|wonton|lasa', t):
            return LAC
        return BAZ
    if w in ('pizza', 'pizzas'):
        if re.search(r'congel|cong\.', t):
            return CON
        if re.search(r'premezcla|condimento|salsa', t):
            return ALM
        return CON
    if w in ('medallon', 'medallones', 'nuggets', 'bocaditos', 'bocadito'):
        if re.search(r'perro|gato|zoo|mascota|pets', t):
            return MAS
        return CON
    if w in ('helado', 'helados', 'hela', 'helad', 'hel', 'palito'):
        if re.search(r'cuchara|maquina|molde|salado|palitos? de (helado|madera)', t):
            return HOG
        return CON
    if w in ('vaso', 'vasos'):
        if re.search(r'yogur|mousse|risotto|pure|menu box|postre', t):
            return LAC
        return HOG
    if w in ('pote', 'potes'):
        if re.search(r'helado|dulce|yogur|queso', t):
            return LAC
        return HOG
    if w in ('lampara', 'lamparas'):
        return HOG
    if w in ('cera', 'ceras'):
        if re.search(r'depil|cabello|pelo|peinar|modeladora', t):
            return PER
        return LIM
    if w in ('esmalte', 'esmaltes'):
        if re.search(r'sintetico|pintura|metal|madera|latex|litro|\blt\b|\b1 ?l\b|4 ?l\b', t):
            return BAZ
        return PER
    if w == 'pinza' and re.search(r'depil|ceja|cutic', t):
        return PER
    if w == 'media' and re.search(r'barra|pan\b|integral|luna', t):
        return PAN
    if w == 'carpa':
        return CAR if re.search(r'congel|eviscer|\bkg\b|pescado', t) else BAZ
    if w in ('repuesto', 'repuestos', 'rep'):
        return None  # mirar la palabra siguiente
    if w in ('juego', 'juegos', 'jgo', 'jue', 'jueg'):
        if re.search(r'sabana|cubierto|vaso|copa|taza|plato|toalla|ollas|sartenes|cuchillo|te\b|mate|bano|cocina', t):
            return HOG
        return BAZ
    if w == 'esponja':
        if re.search(r'bano|corporal|baño|maquill|facial|natural de mar|exfoli', t):
            return PER
        return LIM
    if w == 'fideos' and re.search(r'fresco|al huevo fresco', t):
        return LAC
    if w in ('tarta', 'tartas', 'empanada', 'empanadas'):
        if re.search(r'congel|cong\.', t):
            return CON
        return CON
    if w in ('pano', 'panos'):
        if re.search(r'cocina|repasador|multiuso|limpieza|microfibra|piso|rejilla|amarillo|absorbente', t):
            return LIM
        return LIM
    return HEAD.get(w)


# Respaldo: palabras clave en todo el texto (solo si la palabra inicial no dijo nada).
FALLBACK = [
    (MAS, r'\bperro|\bgato|mascota|piedras sanit|dog chow|cat chow|pedigree|whiskas|eukanuba|pro plan|sabrositos|dogui'),
    (BEB, r'\bpanal|panales|mamadera|chupete|leche infantil|nutrilon|\bbebe\b|\bbaby\b'),
    (BEBI, r'\bvino\b|\bvin\.|cerveza|gaseosa|\bagua\b|\bjugo\b|espumante|champagne|sidra|whisky|vodka|\bgin\b|fernet|aperitivo|licor|malbec|cabernet|merlot|syrah|chardonnay|torrontes|sauv'),
    (PER, r'shampoo|acondicion|desodorante|antitransp|\bdeo\b|pasta dental|crema dental|dentifr|toalla fem|\bjabon de tocador|perfume|colonia|esmalte de unas|coloracion|tintura|maquill'),
    (LIM, r'detergente|lavandina|limpiador|suavizante|quitaman|desinfect|insecticida|aromatiz|residuo|limpia '),
    (LAC, r'\bqueso|\bqso\b|\byog|\bleche\b|manteca|ricota|ricotta|jamon|salame|mortadela|fiambre|salchich|\bhuevo'),
    (CAR, r'\bcarne\b|picada|nalga|cuadril|asado|vacio\b|matambre|\bbife|\blomo\b|peceto|pollo|pechuga|suprema|milanesa|hamburgues|cerdo|chorizo|morcilla|merluza|pescado|\bfilet'),
    (FRU, r'x ?kg.*(papa|batata|cebolla|zanahoria|zapallo|manzana|banana|naranja|limon|pera|uva|tomate|lechuga)|(papa|batata|cebolla|zanahoria|zapallo|manzana|banana|naranja|mandarina|limon|lechuga) x ?kg'),
    (CON, r'congel|\bcong\.|helado|prefrit|mc ?cain'),
    (PAN, r'\bgall\.|galletit|galleta|alfajor|\balf\b|budin|bizcoch|tostada|\bpan\b|chocolate|bombon|caramelo|chicle|golosin|turron|oblea'),
    (ALM, r'\bfid\.|\bfideo|\barroz|harina|aceite|azucar|yerba|\bcafe\b|\bte\b|mate cocido|vinagre|mayonesa|ketchup|mostaza|\bsalsa|lenteja|poroto|garbanz|arveja|\batun\b|mermelada|\bmerm\b|\bmiel\b|polenta|avena|cereal|granola|caldo|\bsopa|condimento|pimienta|aceituna|\bmani\b|almendra|nuez|nueces|semilla|gelatina|edulcorante|\bpure\b|snack|conserva|premezcla|dulce de membrillo|dulce de batata|\bdul\b'),
    (HOG, r'tupper|hermetic|recipiente|contenedor|frasco|bolsas? (zip|hermet|freezer)|\bfilm\b|aluminio|servillet|\bvaso|\bplato|cubierto|\bpila\b|\bpilas\b|lampara|\bvela|encendedor|fosforo|sarten|\bolla|\btaza|\bjarra|fuente|bandeja|cuchillo|repasador|\btermo\b|bombilla|toallon|sabana|almohada'),
]
FALLBACK = [(s, re.compile(r)) for s, r in FALLBACK]


def cat(desc, marca=''):
    s = _cat(desc)
    t = N(desc)
    return ajuste(s, t)


def ajuste(s, t):
    """Correcciones finales para cruces típicos."""
    if s in (FRU, ALM, CAR) and re.search(r'\bcongelad[oa]s?\b|\bcong\b|\(cong\)', t):
        return CON
    if s == FRU:
        if re.search(r'\bbot\b|\blat\b|\bcc\b|\bml\b|\bltr?\b|fizz|gaseosa|vodka|\bpet\b', t) and not re.search(r'congel|\bkg\b', t):
            return BEBI
        if re.search(r'\bpast\b|gomit|caramel|mogul', t):
            return PAN
        if re.search(r'swift|mc ?cain|corte tradicional|bastones|noisette', t):
            return CON
        if re.search(r'\bcrema\b|\bdp\b|\bdoy\b|en grano|amarilla bulnez|y arvejas', t):
            return ALM
        if re.search(r'chocolate|\bchoc\b|banad', t):
            return PAN
        if re.search(r'aroma|pinito|aromat|perfum|esmalte|guante|plato', t):
            return LIM if re.search(r'aroma|pinito|aromat|perfum', t) else BAZ
        if re.search(r'\blat\b|\blata\b|deshidrat|\bsob\b|untable|mitades|almibar|conserva|triturad|frasco|\bfco\b|desecad|rellenas|mermelada|\bdce\b|dulce|salsa|pure|polvo|seco|secas', t):
            return ALM
    if s == CAR and re.search(r'\batun|anchoa|sardina|caballa|\blat\b|\blata\b|soja|vegetal', t):
        return ALM
    if s == PER:
        if re.search(r'desodorante (de )?amb|\bamb\b|ambiente|downy|suavizante|para ropa|\bropa\b|alcohol de quemar|alcohol fino', t):
            return LIM
    if s == BEB and re.search(r'adulto', t):
        return PER
    if s == BEB and re.search(r'baby alive|disney x|muneca|juguete|plush|peluche|bestway|salvavidas|baby wheels', t):
        return BAZ
    if s in (CON, BEBI, LAC) and re.search(r'whirlpool|whrilpool|no frost|heladera|freezer \d|\d+ ?litros|hot wheels|anticongel|refrigerante', t):
        return BAZ
    if s == LAC and re.search(r'sorp(resa)? \d|juguete', t):
        return BAZ
    return s


def _cat(desc):
    t = N(desc)
    words = re.findall(r'[a-z0-9]+\.?|[a-z]+', t)
    words = [w.rstrip('.') for w in words if not w[0].isdigit()]
    # frases de dos palabras primero (ej. "mate cocido", "pan rallado")
    for i, w in enumerate(words[:4]):
        if w in SKIP:
            continue
        two = w + ' ' + words[i + 1] if i + 1 < len(words) else ''
        if two in HEAD and two not in ('tapa de',):
            return HEAD[two]
        s = especial(w, t)
        if s:
            return s
    for s, r in FALLBACK:
        if r.search(t):
            return s
    return BAZ


# Ilustración (emoji) por tipo de producto: gana la palabra que aparece primero en el nombre.
ICONOS = [
    ('🍷', r'vino|malbec|cabernet|merlot|syrah|chardon|torrontes|moscato|tinto\b|rosado\b|sauv'), ('🍾', r'espumante|champa|sidra'),
    ('🍺', r'cerveza|\bcerv\b'), ('🥃', r'whisk|fernet|vodka|\bgin\b|\bron\b|licor|aperitivo|amargo|vermou|anis|tequila|cynar|campari|gancia'),
    ('🥤', r'gaseosa|coca|pepsi|sprite|fanta|seven|7 ?up|energizante|red ?bull|monster|isotonic|gatorade|powerade|saborizada|tonica|soda'),
    ('💧', r'\bagua\b'), ('🧃', r'\bjugo|baggio|cepita|ades\b|nectar'), ('☕', r'\bcafe|capsula|cappuccino|nescafe'),
    ('🍵', r'\bte\b|\btea\b|mate cocido|matecocido|yerba|tisana|manzanilla en saq'),
    ('🥛', r'\bleche|chocolatada|kefir'), ('🍦', r'helad|\bhela\b|palito|bombon helado'), ('🥣', r'\byog|cereal|copos|granola|avena'),
    ('🧀', r'queso|\bqso|\bques\b|muzza|mozza|provol|ricot|cheddar|gouda|brie|reggian|sardo|parmesan|fontina|cremoso|port salut|mascarpone'),
    ('🧈', r'manteca|margarina'), ('🥚', r'huevo'), ('🥓', r'jamon|paleta coc|bondiola|panceta|fiambre|salam|mortadela|leberwurst|lomito'),
    ('🌭', r'salchich|chorizo|morcilla|longaniza'), ('🍗', r'pollo|pechuga|suprema|alitas|pata muslo|nuggets'),
    ('🥩', r'carne|asado|bife|nalga|cuadril|vacio|matambre|peceto|lomo|picada|milanesa|cerdo|cordero|osobuco|roast|entrana|costilla'),
    ('🍔', r'hamburgues|\bhamb\b|medallon'), ('🐟', r'merluza|pescado|filet|salmon|atun|caballa|sardina|anchoa|trucha|abadejo'),
    ('🦐', r'langostin|mariscos|camaron'), ('🍕', r'pizza|prepizza'), ('🥟', r'empanad|tapa.*empan|tapas? de|pascualina'),
    ('🍝', r'fideo|\bfid\b|tallarin|spaghetti|tirabuzon|mostachol|ravioles|sorrentin|noquis|canelon|lasagn|capelet|pasta'),
    ('🍚', r'arroz|risotto'), ('🌾', r'harina|premezcla|polenta|semola|fecula|maicena|rebozador|pan rallado'),
    ('🫒', r'aceite|aceituna|oliva'), ('🧂', r'\bsal\b|pimienta|condimento|oregano|pimenton|comino|canela|laurel|especia|provenzal|chimichurri|adobo|curry'),
    ('🍅', r'tomate|pure de tom|salsa|ketchup'), ('🥫', r'lata|conserva|arvejas|choclo|lenteja|poroto|garbanzo|caldo|sopa|pickles'),
    ('🫙', r'mayonesa|mostaza|aderezo|vinagre|aceto|mermelada|\bmerm\b|jalea|dulce de|miel|untable|hummus|pate'),
    ('🍬', r'azucar|edulcorante|endulzante|stevia'), ('🍿', r'pochoclo|palomitas'),
    ('🥜', r'\bmani\b|almendra|nuez|nueces|castana|pistach|pasas|frutos secos|semillas|mix (de )?frutos|garrapin'),
    ('🥔', r'papas? fritas|chips|snack|nachos|palitos|chizito|krachitos|pringles|lays|doritos|saladix|cono'),
    ('🍫', r'chocolate|\bchoc\b|bombon|cacao|nugaton|tableta|block|rocklets|huevo de pascua'),
    ('🍪', r'galletit|galleta|\bgall\b|\bgalle|cookies|oblea|crackers|pepas|vainillas|bizcocho'),
    ('🍰', r'alfajor|\balf\b|budin|bizcochuelo|torta|madalena|magdalena|pionono|brownie|muffin|donut|pastafrola|pan dulce|turron|flan|postre'),
    ('🍬', r'caramelo|gomita|chicle|chupetin|pastilla|confite|golosina|mogul|regaliz'),
    ('🍞', r'\bpan\b|lactal|tostada|grisin|baguette|medialuna|factura|tortilla|rosca'),
    ('🥔', r'\bpapa\b|batata'), ('🧅', r'cebolla|\bajo\b|puerro|verdeo'), ('🥕', r'zanahoria|remolacha'),
    ('🥬', r'lechuga|acelga|espinaca|rucula|repollo|radicheta|hojas|apio|albahaca|perejil|brocoli'),
    ('🎃', r'zapall|calabaza|anco'), ('🍆', r'berenjena'), ('🫑', r'morron|pimiento'), ('🥒', r'pepino'), ('🌽', r'choclo|maiz'),
    ('🍄', r'champi|hongo|portobello'), ('🍎', r'manzana'), ('🍌', r'banana'), ('🍊', r'naranja|mandarina|pomelo'),
    ('🍋', r'limon|lima\b'), ('🍐', r'\bpera'), ('🍇', r'\buva'), ('🍓', r'frutilla|frambuesa|arandano|mora'), ('🍑', r'durazno'),
    ('🥑', r'palta'), ('🍍', r'anana'), ('🥝', r'kiwi'), ('🍈', r'melon|sandia'), ('🍒', r'cereza|ciruela'),
    ('🧼', r'jabon|\bjab\b|lavavajilla|detergente'), ('🧴', r'shampoo|\bsha\b|shamp|acondicion|acond|crema|locion|emulsion|gel|protector solar|bronceador|balsamo|serum|mascarilla|aceite corporal|enjuague|suavizante'),
    ('🪥', r'cepillo dent|cepillo de dient|dental|dentifric|hilo dental|colgate|oral'), ('🧻', r'papel higien|rollo de cocina|servillet|panuelo|toalla de papel'),
    ('🌸', r'perfume|colonia|eau de|fragancia|desodorante|antitransp|\bdeo\b|\bdes\b|aromatiz|difusor|sahumerio|esencia|pino'),
    ('💄', r'labial|maquill|esmalte|rimel|mascara de pest|delineador|base de|coloracion|tintura|koleston'),
    ('🪒', r'afeit|gillette|prestobarba|maquinita|depil'), ('🩹', r'toallas? fem|toallita|prot\.? ?diario|protector diario|tampon|apositos|curita|algodon|hisopo|preserv|alcohol'),
    ('🧽', r'esponja|virulana|fibra|rejilla|\bpano|trapo|franela|microfibra|guante'), ('🧹', r'escob|secador|mopa|balde|plumero|cabo'),
    ('🫧', r'limpia|lavandina|desinfect|cloro|quitaman|blanquea|lustra|cera\b|desengras|destapa|perfumina'),
    ('🗑️', r'residuo|consorcio'), ('🦟', r'insectic|repelente|raid|fuyi|mosquit|cucarach|hormig'),
    ('👶', r'panal|mamadera|chupete|tetina|bebe|baby|infantil|nutrilon|nidina|\bnan\b|toallitas humed'),
    ('🐕', r'perro|dog|cachorro|canin'), ('🐈', r'\bgato|cat\b|felin|piedras sanit|arena'), ('🐾', r'mascota|alim'),
    ('🥡', r'tupper|hermetic|recipiente|contenedor|lunch|vianda'), ('🫙', r'frasco|tarro|pote'), ('🧊', r'congel|hielo'),
    ('🍽️', r'plato|cubierto|cuchar|tenedor|cuchillo|bandeja|fuente|bowl|ensaladera'), ('🥛', r'\bvaso|copa'), ('☕', r'taza|mug|jarro'),
    ('🍳', r'sarten|olla|cacerola|wok|budinera|tartera|asadera|molde|pava|cafetera|tostadora|licuadora|microondas|horno|batidora|procesadora|airfryer'),
    ('🧉', r'\bmate\b|bombilla|termo'), ('🕯️', r'vela'), ('💡', r'lampara|\bled\b|foco|linterna'), ('🔋', r'\bpila|bateria'),
    ('🔥', r'encendedor|fosforo|carbon|iniciador'), ('🛏️', r'sabana|almohada|acolchado|frazada|manta|colchon|cubrecama'),
    ('🛁', r'toallon|toalla'), ('🧺', r'canasto|cesto|organizador|percha|broche|tender'),
    ('👕', r'remera|\brem\b|buzo|camisa|campera|pantalon|jean|short|bermuda|vestido|pijama|boxer|calza|top|musculosa|pollera|blusa|medias|soquete|body|malla|bikini|hg\b'),
    ('👟', r'zapatilla|ojota|sandalia|pantufla|zueco|\bhav\b|havaianas'), ('🧸', r'juguete|muneca|muneco|peluche|pelota|puzzle|playset|vehiculo|auto|camion|globo|juego|slime|lanzador|pistola'),
    ('📚', r'\blb\b|libro|cuaderno|agenda|boligrafo|lapiz|lapices|marcador|resaltador|crayon|tempera|carpeta|cartuchera'),
    ('📱', r'celular|cargador|cable|auricular|parlante|mouse|teclado|notebook|tablet|monitor|smartwatch|pendrive|impresora'),
    ('🪑', r'silla|mesa|banqueta|sillon|reposera|estante'), ('🪴', r'maceta|planta|tierra|fertiliz|semilla'),
    ('🎄', r'arbol|navidad|guirnalda|adorno|luces'), ('🧳', r'valija|mochila|bolso|cartera|bandolera'),
    ('🔧', r'herramienta|taladro|alicate|llave|pinza|destornill|lija|masilla|cinta|pegamento|adhesivo|lubric|aceite .*w'),
]
ICONOS_RE = [(e, re.compile(r)) for e, r in ICONOS]
SEC_ICONO = {BEB: '👶', MAS: '🐾', BEBI: '🥤', LAC: '🧀', CAR: '🥩', FRU: '🥬', CON: '🧊', PAN: '🍪', LIM: '🫧',
             PER: '🧴', HOG: '🏠', ALM: '🥫', BAZ: '🛍️'}


def icono(desc, sec):
    t = N(desc)
    mejor, pos = None, 10 ** 9
    for e, r in ICONOS_RE:
        m = r.search(t)
        if m and m.start() < pos:
            mejor, pos = e, m.start()
    return mejor or SEC_ICONO.get(sec, '🛒')
