"""Page texts in German and Spanish, looked up by the English text."""
from .data import GUIDES
from .guide_i18n import GUIDE

UI = """
Listings|Angebote|Ofertas
Buying guide|Kaufratgeber|Guía de compra
Demo mode: every listing below is invented.|Demo-Modus: Alle Angebote unten sind erfunden.|Modo demo: todas las ofertas de abajo son inventadas.
This page collects flats and houses for sale in seven countries from public portals, compares the price per m² with similar offers and explains what buying involves. It sells nothing and has no link to the portals or sellers.|Diese Seite sammelt Wohnungen und Häuser zum Kauf in sieben Ländern aus öffentlichen Portalen, vergleicht den Preis pro m² mit ähnlichen Angeboten und erklärt, was beim Kauf zu beachten ist. Sie verkauft nichts und ist weder mit den Portalen noch mit den Verkäufern verbunden.|Esta página reúne pisos y casas en venta en siete países a partir de portales públicos, compara el precio por m² con ofertas parecidas y explica qué implica comprar. No vende nada y no tiene relación con los portales ni con los vendedores.
Disclaimer:|Haftungsausschluss:|Aviso:
Everything published here must be verified where it was published and on site: open the original ad, and check price, size, availability, ownership and local rules with the land registry and a notary or lawyer in the property's area. The data is read automatically and may be wrong, outdated or already sold. No guarantee, and no legal, tax or investment advice.|Alles hier Veröffentlichte muss dort geprüft werden, wo es veröffentlicht wurde, und vor Ort: Öffnen Sie die Originalanzeige und klären Sie Preis, Größe, Verfügbarkeit, Eigentum und örtliche Regeln beim Grundbuchamt und mit einem Notar oder Anwalt in der Region der Immobilie. Die Daten werden automatisch gelesen und können falsch, veraltet oder schon verkauft sein. Ohne Gewähr; keine Rechts-, Steuer- oder Anlageberatung.|Todo lo publicado aquí debe verificarse donde se publicó y en la zona del inmueble: abra el anuncio original y compruebe precio, superficie, disponibilidad, propiedad y normas locales en el registro y con un notario o abogado de la zona. Los datos se leen automáticamente y pueden ser erróneos, antiguos o de inmuebles ya vendidos. Sin garantía; no es asesoramiento legal, fiscal ni de inversión.
Last scan: {date}|Letzter Scan: {date}|Último rastreo: {date}
Countries|Länder|Países
Type|Art|Tipo
Flats and houses|Wohnungen und Häuser|Pisos y casas
Flats|Wohnungen|Pisos
Houses|Häuser|Casas
Minimum price (€)|Mindestpreis (€)|Precio mínimo (€)
Remove from the list|Aus der Liste entfernen|Quitar de la lista
Suspiciously cheap (50% or more below the median)|Verdächtig billig (50 % oder mehr unter dem Median)|Sospechosamente baratas (50 % o más por debajo de la mediana)
With a warning (occupied, auction, needs work …)|Mit Warnhinweis (vermietet, Versteigerung, sanierungsbedürftig …)|Con alerta (ocupada, subasta, para reformar…)
Removed by your choices above: {n}.|Durch Ihre Auswahl oben entfernt: {n}.|Quitadas por las casillas de arriba: {n}.
Without a direct link to the ad|Ohne direkten Link zur Anzeige|Sin enlace directo al anuncio
Old ads, which may be withdrawn (Fincaraíz)|Alte Anzeigen, die zurückgezogen sein können (Fincaraíz)|Anuncios antiguos, que pueden estar retirados (Fincaraíz)
Open the ad|Anzeige öffnen|Abrir el anuncio
Open the portal's list|Liste des Portals öffnen|Abrir el listado del portal
Old ad: it may be withdrawn, and the portal may then show a list.|Alte Anzeige: Sie kann zurückgezogen sein; das Portal zeigt dann eventuell eine Liste.|Anuncio antiguo: puede estar retirado, y entonces el portal puede mostrar un listado.
Maximum price (€)|Höchstpreis (€)|Precio máximo (€)
Maximum price in Colombia (€)|Höchstpreis in Kolumbien (€)|Precio máximo en Colombia (€)
Sort by|Sortieren nach|Ordenar por
Furthest below median|Am weitesten unter dem Median|Más por debajo de la mediana
Lowest price|Niedrigster Preis|Precio más bajo
Lowest price per m²|Niedrigster Preis pro m²|Precio por m² más bajo
Highest estimated rental yield|Höchste geschätzte Mietrendite|Mayor rentabilidad de alquiler estimada
Estimated rent: about {r} a month · {y}% a year before costs|Geschätzte Miete: etwa {r} im Monat · {y} % im Jahr vor Kosten|Alquiler estimado: unos {r} al mes · {y} % al año antes de gastos
Estimated rent once renovated: about {r} a month|Geschätzte Miete nach Sanierung: etwa {r} im Monat|Alquiler estimado una vez reformada: unos {r} al mes
average rent: {p}|Durchschnittsmiete: {p}|alquiler medio: {p}
Unusually high: the home or its area probably rents below average.|Ungewöhnlich hoch: Die Immobilie oder ihre Lage bringt vermutlich weniger Miete als der Durchschnitt.|Inusualmente alta: es probable que la vivienda o su zona se alquile por menos de la media.
Estimated rent|Geschätzte Miete|Alquiler estimado
is the average asking rent per m² of the city or area named on the card, times the size; anything above 100 m² counts half. It is for letting by the month, unfurnished and without bills, not by the day. The yearly yield is that rent divided by the asking price, before purchase costs, service charges, empty months, repairs and taxes, so the real return is clearly lower. Cheap homes often rent below average. Places without a usable source show no estimate.|ist die durchschnittliche Angebotsmiete pro m² der auf der Karte genannten Stadt oder Gegend mal Fläche; was über 100 m² liegt, zählt halb. Sie gilt für monatliche Vermietung, unmöbliert und ohne Nebenkosten, nicht für tageweise. Die Jahresrendite ist diese Miete geteilt durch den Angebotspreis, vor Kaufnebenkosten, Hausgeld, Leerstand, Reparaturen und Steuern; der echte Ertrag ist also deutlich niedriger. Günstige Immobilien bringen oft weniger Miete als der Durchschnitt. Orte ohne brauchbare Quelle haben keine Schätzung.|es el alquiler medio anunciado por m² de la ciudad o zona que indica la tarjeta, multiplicado por la superficie; lo que pasa de 100 m² cuenta la mitad. Vale para alquilar por meses, sin muebles ni suministros, no por días. La rentabilidad anual es ese alquiler dividido por el precio anunciado, antes de gastos de compra, comunidad o administración, meses vacíos, reparaciones e impuestos, así que la real es claramente menor. Las viviendas baratas suelen alquilarse por menos de la media. Los lugares sin una fuente útil no llevan estimación.
Newest first|Neueste zuerst|Más recientes primero
first seen {date}|zuerst gesehen am {date}|visto por primera vez el {date}
Show|Anzeigen|Mostrar
All with a price|Alle mit Preis|Todos con precio
Good prices only|Nur gute Preise|Solo buenos precios
Results without a price|Ergebnisse ohne Preis|Resultados sin precio
Hidden by me|Von mir ausgeblendet|Ocultas por mí
Hide|Ausblenden|Ocultar
Show again|Wieder anzeigen|Mostrar de nuevo
Hidden by you: {n}.|Von Ihnen ausgeblendet: {n}.|Ocultas por usted: {n}.
Scan now|Jetzt scannen|Rastrear ahora
Good price|Guter Preis|Buen precio
means at least 20% below the median asking price per m² of at least five comparable listings found in that city, or in the same postcode (Germany) or district (Spain, Colombia and Argentina; on islands the municipality) where there are enough. In Colombia, only homes in estrato 4, 5 or 6 are shown, as stated in ads or, without that, in districts known to be mostly of that kind. They are compared within their estrato where the ad states it or at least three ads from the same district agree on it. Offers that are cheap for a stated reason, such as needed renovation, occupied homes, auctions or ground rent, do not count as good prices. It is not a valuation. At 50% or more below, suspect a mistake, a hidden problem or fraud.|heißt: mindestens 20 % unter dem Median der Angebotspreise pro m² von mindestens fünf vergleichbaren Angeboten in dieser Stadt oder, wenn es genug gibt, in derselben Postleitzahl (Deutschland) oder demselben Viertel (Spanien, Kolumbien und Argentinien; auf Inseln Gemeinde). In Kolumbien erscheinen nur Immobilien in Estrato 4, 5 oder 6: laut Anzeigen oder sonst in Vierteln, die überwiegend als solche bekannt sind. Sie werden innerhalb ihres Estratos verglichen, wenn die Anzeige ihn nennt oder mindestens drei Anzeigen aus demselben Viertel darin übereinstimmen. Angebote, die aus einem genannten Grund billig sind, etwa Sanierungsbedarf, besetzte Wohnungen, Versteigerungen oder Erbbaurecht, zählen nicht als guter Preis. Das ist keine Wertermittlung. Ab 50 % darunter ist ein Fehler, ein verstecktes Problem oder Betrug zu vermuten.|significa al menos un 20 % por debajo de la mediana del precio pedido por m² de cinco o más ofertas comparables en esa ciudad o, si hay suficientes, en el mismo código postal (Alemania) o barrio (España, Colombia y Argentina; en las islas, municipio). En Colombia solo aparecen viviendas de estrato 4, 5 o 6: según los anuncios o, si no lo dicen, en barrios conocidos por ser sobre todo de ese nivel. Se comparan dentro de su estrato si el anuncio lo indica o si al menos tres anuncios del mismo barrio coinciden. Las ofertas baratas por un motivo declarado, como reforma necesaria, viviendas ocupadas, subastas o suelo ajeno, no cuentan como buen precio. No es una tasación. Con un 50 % o más por debajo, sospeche un error, un problema oculto o un fraude.
Show more|Mehr anzeigen|Mostrar más
Orientation, not legal or tax advice. Last reviewed {date}. Items marked “verify” are general knowledge we did not confirm with a source. Have a local lawyer or notary check every purchase.|Orientierung, keine Rechts- oder Steuerberatung. Zuletzt geprüft am {date}. Mit „prüfen“ markierte Punkte sind Allgemeinwissen, das wir nicht mit einer Quelle bestätigt haben. Lassen Sie jeden Kauf von einem Anwalt oder Notar vor Ort prüfen.|Orientación, no asesoramiento legal ni fiscal. Última revisión: {date}. Los puntos marcados «verificar» son conocimiento general que no confirmamos con una fuente. Haga revisar toda compra por un abogado o notario local.
Before you pay anyone, in any country|Bevor Sie irgendjemandem Geld zahlen, in jedem Land|Antes de pagar a nadie, en cualquier país
See the property yourself or send someone you chose.|Sehen Sie die Immobilie selbst an oder schicken Sie jemanden, den Sie ausgewählt haben.|Vea el inmueble en persona o envíe a alguien elegido por usted.
Get the registry extract from the registry, not from the seller.|Holen Sie den Registerauszug beim Register, nicht beim Verkäufer.|Pida el extracto registral en el registro, no al vendedor.
Check that the person selling is the registered owner or holds a valid power of attorney.|Prüfen Sie, ob der Verkäufer eingetragener Eigentümer ist oder eine gültige Vollmacht hat.|Compruebe que quien vende es el titular registrado o tiene un poder válido.
Never send a reservation by money transfer service, crypto or to a private account abroad.|Senden Sie nie eine Reservierung per Geldtransferdienst, Krypto oder auf ein Privatkonto im Ausland.|Nunca envíe una reserva por servicios de envío de dinero, criptomonedas o a una cuenta particular en el extranjero.
Budget purchase costs, repairs and yearly taxes, not only the price.|Planen Sie Nebenkosten, Reparaturen und jährliche Steuern ein, nicht nur den Preis.|Presupueste gastos de compra, reparaciones e impuestos anuales, no solo el precio.
{a}–{b}% purchase costs|{a}–{b} % Kaufnebenkosten|{a}–{b} % de gastos de compra
Requirements|Voraussetzungen|Requisitos
Advice|Tipps|Consejos
Warnings|Warnungen|Advertencias
verify|prüfen|verificar
Sources:|Quellen:|Fuentes:
Search by hand:|Selbst suchen:|Buscar a mano:
Official court auctions|Amtliche Zwangsversteigerungen|Subastas judiciales oficiales
Official auctions (BOE)|Amtliche Versteigerungen (BOE)|Subastas oficiales (BOE)
Exchange rates:|Wechselkurse:|Tipos de cambio:
Listings belong to their portals; open the original before relying on any figure.|Die Angebote gehören ihren Portalen; öffnen Sie das Original, bevor Sie sich auf eine Zahl verlassen.|Las ofertas pertenecen a sus portales; abra el original antes de fiarse de cualquier cifra.
Good price: {p}% below {of}|Guter Preis: {p} % unter {of}|Buen precio: {p} % por debajo de {of}
Suspiciously cheap: {p}% below {of}|Verdächtig billig: {p} % unter {of}|Sospechosamente barato: {p} % por debajo de {of}
{p}% below {of}|{p} % unter {of}|{p} % por debajo de {of}
{p}% above {of}|{p} % über {of}|{p} % por encima de {of}
median of {n} in the city|dem Median von {n} in der Stadt|la mediana de {n} en la ciudad
median of {n} in postcode {z}|dem Median von {n} in der PLZ {z}|la mediana de {n} en el código postal {z}
median of {n} in {z}|dem Median von {n} in {z}|la mediana de {n} en {z}
Cheap for a reason: {p}% below {of}|Aus gutem Grund billig: {p} % unter {of}|Barato por un motivo: {p} % por debajo de {of}
Not rated: may lie elsewhere|Nicht bewertet: liegt eventuell woanders|Sin valorar: puede estar en otro lugar
median of {n} on the island|dem Median von {n} auf der Insel|la mediana de {n} en la isla
State or region|Bundesland oder Region|Estado o región
All states|Alle Bundesländer und Regionen|Todos los estados
City or island|Stadt oder Insel|Ciudad o isla
Arrange|Anordnen|Organizar
By state and city|Nach Region und Stadt|Por estado y ciudad
All in one list|Alles in einer Liste|Todo en una lista
1 result|1 Ergebnis|1 resultado
{n} results|{n} Ergebnisse|{n} resultados
Show all in {c}|Alle in {c} zeigen|Ver todo en {c}
estrato {n}|Estrato {n}|estrato {n}
probably estrato {n}|wahrscheinlich Estrato {n}|probablemente estrato {n}
Link not working? Search for this offer|Link geht nicht? Dieses Angebot suchen|¿No funciona el enlace? Buscar esta oferta
All places|Alle Orte|Todos los lugares
Islands, {c}|Inseln, {c}|Islas, {c}
The district is mostly estrato 4 to 6. Ask for the estrato of this home.|Das Viertel hat überwiegend Estrato 4 bis 6. Fragen Sie nach dem Estrato dieser Immobilie.|El barrio es sobre todo de estrato 4 a 6. Pregunte por el estrato de esta vivienda.
In disadvantaged or very low-income districts (seven Spanish cities)|In benachteiligten oder sehr einkommensschwachen Vierteln (sieben spanische Städte)|En barrios desfavorecidos o de renta muy baja (siete ciudades de España)
The district is, at least partly, on an official list of disadvantaged areas or among those with the lowest income in its city. Visit it by day and by night; letting and reselling can be harder.|Das Viertel steht zumindest teilweise auf einer amtlichen Liste benachteiligter Gebiete oder gehört zu denen mit dem niedrigsten Einkommen der Stadt. Sehen Sie es sich bei Tag und bei Nacht an; Vermieten und Weiterverkaufen können schwieriger sein.|El barrio está, al menos en parte, en una lista oficial de zonas desfavorecidas o entre los de menor renta de su ciudad. Visítelo de día y de noche; alquilar y revender puede ser más difícil.
Needs renovation|Sanierungsbedürftig|Necesita reforma
Checked {date}|Geprüft am {date}|Revisado el {date}
Portal results page|Ergebnisseite eines Portals|Página de resultados de un portal
Not rated: too little data|Nicht bewertet: zu wenig Daten|Sin valorar: faltan datos
Asking {v}|Angebotspreis {v}|Precio pedido: {v}
{n} rooms|{n} Zimmer|Habitaciones: {n}
With purchase costs: about {a} to {b}|Mit Nebenkosten: etwa {a} bis {b}|Con gastos de compra: de {a} a {b} aprox.
No direct link: look for this price and size in the list.|Kein direkter Link: Suchen Sie in der Liste nach diesem Preis und dieser Größe.|Sin enlace directo: busque este precio y estos m² en el listado.
Rules: {c}|Regeln: {c}|Normas: {c}
{a} of {b} results match your filters.|{a} von {b} Ergebnissen passen zu Ihren Filtern.|{a} de {b} resultados coinciden con sus filtros.
Nothing scanned yet. Press “Scan now”.|Noch nichts gescannt. Klicken Sie auf „Jetzt scannen“.|Todavía no hay rastreo. Pulse «Rastrear ahora».
No source is configured yet. Set TAVILY_API_KEY or BRAVE_API_KEY and restart; the README shows how. The buying guide below works without it.|Noch keine Quelle eingerichtet. Setzen Sie TAVILY_API_KEY oder BRAVE_API_KEY und starten Sie neu; die README zeigt wie. Der Kaufratgeber unten funktioniert auch ohne.|Aún no hay ninguna fuente. Defina TAVILY_API_KEY o BRAVE_API_KEY y reinicie; el README explica cómo. La guía de compra funciona sin ello.
Scanning: {a} of {b} searches, {c} results so far.|Scan läuft: {a} von {b} Suchen, bisher {c} Ergebnisse.|Rastreando: {a} de {b} búsquedas, {c} resultados hasta ahora.
The scanner is not responding. Is the Python program still running?|Der Scanner antwortet nicht. Läuft das Python-Programm noch?|El rastreador no responde. ¿Sigue activo el programa de Python?
Choose at least one country.|Wählen Sie mindestens ein Land.|Elija al menos un país.
Could not load the listings.|Die Angebote konnten nicht geladen werden.|No se pudieron cargar las ofertas.
Flat in {p}|Wohnung in {p}|Piso en {p}
House in {p}|Haus in {p}|Casa en {p}
Flat, outside {c} or place unclear: {p}|Wohnung, außerhalb von {c} oder Ort unklar: {p}|Piso, fuera de {c} o lugar sin confirmar: {p}
House, outside {c} or place unclear: {p}|Haus, außerhalb von {c} oder Ort unklar: {p}|Casa, fuera de {c} o lugar sin confirmar: {p}
Flat, {c} or nearby|Wohnung, {c} oder Umgebung|Piso, {c} o alrededores
House, {c} or nearby|Haus, {c} oder Umgebung|Casa, {c} o alrededores
Results page: flats in {c}|Ergebnisseite: Wohnungen in {c}|Página de resultados: pisos en {c}
Results page: houses in {c}|Ergebnisseite: Häuser in {c}|Página de resultados: casas en {c}
The ad mentions: {f}.|Die Anzeige nennt: {f}.|El anuncio menciona: {f}.
Built around {y}.|Baujahr etwa {y}.|Construido hacia {y}.
vacant|leerstehend oder bezugsfrei|libre
renovated|saniert oder renoviert|reformado
listed building|Denkmalschutz|edificio protegido
balcony|Balkon|balcón
terrace|Terrasse|terraza
garden|Garten|jardín
garage or parking|Garage oder Stellplatz|garaje o aparcamiento
lift|Aufzug|ascensor
cellar or storage room|Keller oder Abstellraum|sótano o trastero
fitted kitchen|Einbauküche|cocina equipada
furnished|möbliert|amueblado
pool|Pool|piscina
sea or river view|Meer- oder Flussblick|vistas al mar o al río
ground floor|Erdgeschoss|planta baja
top floor|Dachgeschoss|última planta
no agent commission|provisionsfrei|sin comisión
Someone else keeps the right to live there or use it (usufruct / lifetime right).|Jemand anderes behält das Recht, dort zu wohnen oder es zu nutzen (Nießbrauch / Wohnrecht).|Otra persona conserva el derecho a vivir allí o usarlo (usufructo o derecho vitalicio).
Occupied or not visitable: eviction can take years and is at your cost.|Besetzt oder nicht zu besichtigen: Eine Räumung kann Jahre dauern und geht auf Ihre Kosten.|Ocupado o no visitable: el desalojo puede tardar años y lo paga usted.
Sold with a tenant: you may not be able to move in.|Wird vermietet verkauft: Sie können eventuell nicht einziehen.|Se vende con inquilino: quizá no pueda entrar a vivir.
You buy the building but not the land, and pay ground rent.|Sie kaufen das Gebäude, nicht das Grundstück, und zahlen Erbbauzins.|Compra el edificio, no el suelo, y paga un canon por él.
Possession or assigned rights only, not registered ownership.|Nur Besitz oder abgetretene Rechte, kein eingetragenes Eigentum.|Solo posesión o derechos cedidos, no propiedad inscrita.
Auction or repossession: usually no warranty, often no viewing, deposit needed.|Versteigerung oder Bankverwertung: meist ohne Gewährleistung, oft ohne Besichtigung, Sicherheitsleistung nötig.|Subasta o embargo: normalmente sin garantía, a menudo sin visita, con depósito.
A share of the property, not all of it.|Nur ein Anteil an der Immobilie, nicht die ganze.|Una parte del inmueble, no todo.
Needs major work: get a builder's quote before comparing the price.|Größere Arbeiten nötig: Holen Sie ein Handwerkerangebot ein, bevor Sie den Preis vergleichen.|Necesita obras importantes: pida un presupuesto antes de comparar el precio.
New or not built yet: developer and delay risk. Catalogue houses often exclude the plot.|Neu oder noch nicht gebaut: Bauträger- und Verzögerungsrisiko. Kataloghäuser sind oft ohne Grundstück.|Nuevo o sin construir: riesgo de la promotora y de retraso. Las casas de catálogo suelen excluir el terreno.
Wording typical of advance-payment fraud. Do not send money.|Typische Formulierung von Vorkassebetrug. Überweisen Sie kein Geld.|Texto típico del fraude de pago por adelantado. No envíe dinero.
"""


def guide_texts(g):
    yield from (g["name"], g["costs_note"], g["access"])
    for key in ("requirements", "advice", "warnings", "sources"):
        yield from (row[0] for row in g[key])


TEXTS = {en: {"de": de, "es": es} for en, de, es in (line.split("|") for line in UI.strip().split("\n"))}
for _code, _g in GUIDES.items():
    for _en, _de, _es in zip(guide_texts(_g), GUIDE[_code]["de"], GUIDE[_code]["es"], strict=True):
        TEXTS[_en] = {"de": _de, "es": _es}
