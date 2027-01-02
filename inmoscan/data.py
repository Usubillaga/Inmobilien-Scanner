"""Cities to scan and the buying guide of each country.

Guide entries are (text, checked). checked=True: backed by a source listed for
that country, read in search results on REVIEWED. checked=False: general
knowledge that was not confirmed, so the page tells the reader to verify it.
"""
from datetime import datetime, timezone

from . import islands
from .colombian import DEPARTMENT

REVIEWED = "2027-01-01"

# The capitals of the German states that are not in the list for another reason, and the surroundings of all of them.
CAPITALS = ["Kiel", "Schwerin", "Bremen", "Dresden", "Saarbrücken", "Potsdam", "Mainz", "Wiesbaden", "Düsseldorf", "Stuttgart", "München"]
CAPITALS += [f"{c} (Umland)" for c in ["Berlin", "Erfurt", "Magdeburg", *CAPITALS]]

# In order of priority: a scan with a credit limit starts with the first countries.
CITIES = {
    "DE": ["Leipzig", "Chemnitz", "Magdeburg", "Halle (Saale)", "Gelsenkirchen", "Berlin",
           "Erfurt", "Jena", "Weimar", "Gera", "Suhl", "Altenburg", "Ilmenau", "Arnstadt", "Hamburg", "Hamburg (Umland)", "Hannover", "Hannover (Umland)", *CAPITALS, *islands.GERMAN],
    "ES": ["Valencia", "Alicante", "Murcia", "Almería", "Madrid", "Sevilla", "Zaragoza", "Málaga", "Santander", "Bilbao", "San Sebastián", "Vitoria", *islands.SPANISH],
    # Bogotá and the capitals of the other 31 departments.
    "CO": ["Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena", "Santa Marta", "San Andrés", "Pereira", "Bucaramanga",
           "Cúcuta", "Ibagué", "Armenia", "Manizales", "Villavicencio", "Pasto", "Montería", "Neiva", "Popayán", "Valledupar",
           "Sincelejo", "Riohacha", "Tunja", "Yopal", "Florencia", "Quibdó", "Arauca", "Mocoa", "Leticia",
           "San José del Guaviare", "Inírida", "Mitú", "Puerto Carreño"],
    "AR": ["Buenos Aires", "Córdoba", "Rosario", "Mendoza"],
    "PY": ["Asunción", "Encarnación", "San Bernardino", "Luque"],
    "UY": ["Montevideo", "Maldonado", "Colonia del Sacramento", "Salto"],
    "PA": ["Ciudad de Panamá", "David", "Coronado", "La Chorrera"],
}
# The state (Bundesland, comunidad autónoma, departamento, provincia) of each place.
_REGIONS = {
    "DE": {"Sachsen": ["Leipzig", "Chemnitz", "Dresden", "Dresden (Umland)"], "Sachsen-Anhalt": ["Magdeburg", "Magdeburg (Umland)", "Halle (Saale)"], "Nordrhein-Westfalen": ["Gelsenkirchen", "Düsseldorf", "Düsseldorf (Umland)"],
           "Berlin": ["Berlin", "Berlin (Umland)"], "Brandenburg": ["Potsdam", "Potsdam (Umland)"], "Bremen": ["Bremen", "Bremen (Umland)"],
           "Hessen": ["Wiesbaden", "Wiesbaden (Umland)"], "Rheinland-Pfalz": ["Mainz", "Mainz (Umland)"], "Saarland": ["Saarbrücken", "Saarbrücken (Umland)"],
           "Baden-Württemberg": ["Stuttgart", "Stuttgart (Umland)"], "Bayern": ["München", "München (Umland)"],
           "Thüringen": ["Erfurt", "Erfurt (Umland)", "Jena", "Weimar", "Gera", "Suhl", "Altenburg", "Ilmenau", "Arnstadt"],
           "Mecklenburg-Vorpommern": ["Schwerin", "Schwerin (Umland)", "Rügen", "Usedom", "Hiddensee", "Poel"],
           "Schleswig-Holstein": ["Kiel", "Kiel (Umland)", "Sylt", "Fehmarn", "Föhr", "Amrum", "Pellworm", "Helgoland"],
           "Niedersachsen": ["Borkum", "Juist", "Norderney", "Baltrum", "Langeoog", "Spiekeroog", "Wangerooge", "Hannover", "Hannover (Umland)"], "Hamburg": ["Hamburg", "Hamburg (Umland)"]},
    "ES": {"Comunitat Valenciana": ["Valencia", "Alicante"], "Región de Murcia": ["Murcia"], "Andalucía": ["Almería", "Sevilla", "Málaga"], "Aragón": ["Zaragoza"], "Cantabria": ["Santander"],
           "Comunidad de Madrid": ["Madrid"], "País Vasco": ["Bilbao", "San Sebastián", "Vitoria"], "Illes Balears": ["Mallorca", "Ibiza", "Menorca", "Formentera"],
           "Canarias": ["Tenerife", "Gran Canaria", "Lanzarote", "Fuerteventura", "La Palma", "La Gomera", "El Hierro"]},
    "CO": {"Bogotá, D. C.": ["Bogotá"]} | {region: [city] for city, region in DEPARTMENT.items()},
    "AR": {"Ciudad Autónoma de Buenos Aires": ["Buenos Aires"], "Córdoba": ["Córdoba"], "Santa Fe": ["Rosario"], "Mendoza": ["Mendoza"]},
    "PY": {"Asunción": ["Asunción"], "Itapúa": ["Encarnación"], "Cordillera": ["San Bernardino"], "Central": ["Luque"]},
    "UY": {"Montevideo": ["Montevideo"], "Maldonado": ["Maldonado"], "Colonia": ["Colonia del Sacramento"], "Salto": ["Salto"]},
    "PA": {"Panamá": ["Ciudad de Panamá"], "Chiriquí": ["David"], "Panamá Oeste": ["Coronado", "La Chorrera"]},
}
REGION = {f"{c}/{city}": region for c, regions in _REGIONS.items() for region, cities in regions.items() for city in cities}
# Hardly any home there is in estrato 4 to 6.
_RARE = {"Quibdó", "Arauca", "Mocoa", "Leticia", "San José del Guaviare", "Inírida", "Mitú", "Puerto Carreño"}
# Small markets change little and cost as many credits as large ones.
# Nor is there a reason to renew the expensive Basque cities more often.
_SMALL = {"Hamburg", "Hamburg (Umland)", "Hannover", "Hannover (Umland)", "Ilmenau", "Arnstadt", *CAPITALS, "Sevilla", "Zaragoza", "Málaga", "Santander", "Bilbao", "San Sebastián", "Vitoria", *islands.GERMAN[4:], "Formentera", "La Palma", "La Gomera", "El Hierro"}

# The weekly scan leaves these places out until that day (UTC), because January's free credits are used up.
START = {"ES/San Sebastián": datetime(2027, 2, 1, tzinfo=timezone.utc), "ES/Vitoria": datetime(2027, 2, 1, tzinfo=timezone.utc)}


def weeks(country, city):
    """How many weeks a place's results stay before the weekly scan renews them."""
    if country in ("DE", "ES"):
        return 4 if city in _SMALL else 1 if country == "ES" else 2  # the credits saved pay for the state capitals
    return 2 if city in CITIES["CO"][:12] else 8 if city in _RARE else 4


GUIDES = {
    "DE": {
        "name": "Germany",
        "costs": (5, 12),
        "costs_note": "Property transfer tax 3.5–6.5% depending on the state, plus notary and land registry (about 1.5–2%) and, if there is an agent, often up to about 3.57%.",
        "access": "Open to foreigners. Buying gives no right of residence.",
        "requirements": [
            ("Passport or ID, and your German tax ID if you have one.", False),
            ("The contract is only valid if signed before a notary. A private reservation or handshake does not bind the seller.", False),
            ("Budget the transfer tax by state: 3.5% Bavaria; 5% Baden-Württemberg, Lower Saxony, Rhineland-Palatinate, Saxony-Anhalt, Thuringia; 5.5% Bremen, Hamburg, Saxony; 6% Berlin, Hesse, Mecklenburg-Vorpommern; 6.5% Brandenburg, North Rhine-Westphalia, Saarland, Schleswig-Holstein.", True),
            ("Proof of funds or a bank's financing confirmation. Non-residents usually need far more equity.", False),
        ],
        "advice": [
            ("Read a current Grundbuch extract: owner, rights of way and lifetime rights (section II), mortgages (section III).", False),
            ("For a flat, ask for the declaration of division, the last three owners' meeting minutes, the reserve fund and the monthly Hausgeld.", False),
            ("Ask for the energy certificate and price the heating and insulation work before you offer.", False),
            ("Court auctions (zvg-portal.de) can be cheap. Read the court's valuation report and bring the required security deposit.", False),
            ("On the islands, ask the municipality about the second-home tax, and whether holiday letting or use as a second home is allowed for that flat.", False),
        ],
        "warnings": [
            ("Very cheap flats in shrinking towns often come with vacancy, special levies and little chance of resale.", False),
            ("“Erbbaurecht” means the land is not yours. “Vermietet” means a protected tenant stays.", False),
            ("Cash, crypto and gold are not allowed as payment for property.", False),
            ("At auction you buy as seen, without warranty, and may have to evict the occupants.", False),
        ],
        "sources": [
            ("Transfer tax by state, 2026", "https://rechner-hub.de/grunderwerbsteuer/bundeslaender-vergleich/"),
            ("Bremen official: 5.5% since July 2025", "https://www.service.bremen.de/dienstleistungen/grunderwerbsteuer-9673"),
        ],
        "portals": [("Official court auctions", "https://www.zvg-portal.de"), ("ImmoScout24", "https://www.immobilienscout24.de"), ("Immowelt", "https://www.immowelt.de"), ("Kleinanzeigen", "https://www.kleinanzeigen.de")],
    },
    "ES": {
        "name": "Spain",
        "costs": (10, 15),
        "costs_note": "Non-residents typically pay 10–15% on top. Resale homes carry regional transfer tax (ITP), usually 6–10%; new homes carry VAT plus stamp duty instead.",
        "access": "Open to foreigners. The investor “golden visa” ended on 3 April 2025, so buying gives no residence.",
        "requirements": [
            ("NIE (foreigner identification number), needed to sign and pay tax.", True),
            ("A non-resident bank account needs the NIE and a non-residence certificate.", True),
            ("Check the ITP of the region where the home is. Examples: Madrid about 6%, Andalusia 7%. Sources conflict on Valencia (9% or 10%), the top Catalan rate and the Basque Country, which sets its own taxes (4% or 7%; 2.5% for some smaller main homes).", True),
            ("Non-EU buyers may need military authorisation for rural land in certain strategic areas.", False),
        ],
        "advice": [
            ("Get a fresh nota simple from the land registry: owner, mortgages, embargoes, and whether the size matches the cadastre.", False),
            ("Ask for the community's no-debt certificate, the last IBI receipt, the occupancy licence and the energy certificate.", False),
            ("Hire a lawyer who works only for you, not one offered by the agent or developer.", False),
            ("When you later sell as a non-resident, the buyer withholds 3% of the price for the tax office.", True),
            ("On the islands, check three things first: the local tax rates, whether a holiday rental licence is still possible, and whether the home lies in the protected coastal strip.", False),
        ],
        "warnings": [
            ("Listings far below market are often occupied, bare ownership (nuda propiedad), or a bank's claim rather than a home.", False),
            ("The deposit (arras) is normally lost if you withdraw. Do not sign before the registry check.", False),
            ("Rural houses may be built illegally on rustic land and cannot always be legalised.", False),
            ("A tax of up to 100% for non-EU non-residents was proposed but, as last reported, is not law. Recheck before you sign.", True),
            ("Non-residents owe yearly tax on a home they do not rent out.", True),
        ],
        "sources": [
            ("Government portal: taxes when buying", "https://administracion.gob.es/pag_Home/es/Tu-espacio-europeo/derechos-obligaciones/ciudadanos/residencia/compraventa-bienes-inmuebles/impuestos.html"),
            ("Non-resident purchase, NIE and golden visa", "https://wiki.private.law/en/spain-property-purchase"),
            ("Sevilla: disadvantaged areas", "https://www.sevilla.org/eracis/plan-local/plan-local-para-la-cohesion-e-inclusion-social-ciudad-de-sevilla-2024-2028.pdf"),
            ("INE: income by district, 2026", "https://www.ine.es/dyngs/Prensa/UA2026.htm"),
            ("Málaga: disadvantaged areas", "https://derechossociales.malaga.eu/export/sites/dsociales/.galleries/Documentos-Planes-Municipales/PLAN-LOCAL-DE-INTERVENCION-EN-ZONAS-DESFAVORECIDAS-resumen.pdf"),
            ("Madrid: disadvantaged districts", "https://www.madrid.es/UnidadesDescentralizadas/UDGParticipacionCiudadana/1_Inversion_Territorial/04_Estudios_e_informes_tecnicos/Estudio_PIBA_2019_II.pdf"),
            ("Valencia: vulnerable areas, 2022", "https://www.valencia.es/documents/20142/0/INFORME+%C3%81reas+vulnerables+barrios+y+CMSS+-2022.pdf/5ebfc897-e17e-1bb6-51a3-df098d4f9bcb?t=1725533391595"),
            ("Alicante: plan for the northern districts", "https://www.alicante.es/sites/default/files/documentos/documentos/plan-integral-recuperacion-barrios-zona-norte/planzonanorte-presentacion-estudio.pdf"),
            ("Murcia: projects in vulnerable districts", "https://serviciossociales.murcia.es/Servicios-Prestaciones-Sociales-Sector-Prestacion/Vulnerabilidad-social-26/Actuaciones-sociales-en-barrios-vulnerables-298"),
            ("Bilbao: income by district, 2023", "https://www.bilbaoekintza.eus/wp-content/uploads/2025/10/Renta-personal-y-familiar-2023.pdf"),
            ("ITP 2026 by region", "https://www.gibobs.com/blog/itp-2026/"),
            ("ITP in the Basque Country", "https://infoitp.es/pais-vasco/"),
        ],
        "portals": [("Idealista", "https://www.idealista.com"), ("Fotocasa", "https://www.fotocasa.es"), ("Official auctions (BOE)", "https://subastas.boe.es")],
    },
    "AR": {
        "name": "Argentina",
        "costs": (6, 10),
        "costs_note": "Sources put the buyer's total at 6–10%: notary, agent, and the province's share of stamp tax.",
        "access": "Urban homes are open to non-residents. Rural land and border zones are restricted.",
        "requirements": [
            ("Passport and an Argentine tax number. One guide says a non-resident CUIT, obtained through a local representative, replaced the CDI on 2 March 2026; others still describe the CDI. Ask the escribano.", True),
            ("Deed (escritura) before an escribano, who also checks title. You can sign through a special power of attorney.", True),
            ("Be ready to prove the origin of the funds.", False),
            ("Homes in security zones near borders can need prior government authorisation.", False),
        ],
        "advice": [
            ("Choose your own escribano. Ask for the title study, domain report and encumbrance report before paying a reservation.", False),
            ("Agree in writing the currency, the exchange rate and where the payment is made. Prices are usually in US dollars.", False),
            ("Ask for the last expensas statements; high monthly charges explain many cheap flats.", False),
        ],
        "warnings": [
            ("Limits on foreigners buying rural land are in court. On 9 October 2026 the Supreme Court suspended their repeal, so assume they apply until a lawyer confirms otherwise.", True),
            ("A boleto de compraventa is a private contract. You are not the registered owner until the deed is registered.", False),
            ("Off-plan (“en pozo”) flats carry delay, inflation and developer risk.", False),
            ("Moving large sums through informal exchange makes the origin of the money hard to prove when you sell.", False),
        ],
        "sources": [
            ("Court order on the rural land law, Oct 2026", "https://www.palabrasdelderecho.com.ar/articulo/7050/La-Corte-Suprema-decreto-una-medida-cautelar-interina-que-suspendio-el-la-derogacion-de-la-Ley-de-Tierras"),
            ("Foreign buyer requirements 2026", "https://roomix.ai/blog/comprar-casa-siendo-extranjero"),
            ("Buyer costs, July 2026", "https://www.iprofesional.com/realestate/455498-cuales-son-los-gastos-que-aparecen-al-comprar-una-propiedad-y-cuanto-terminan-sumando"),
        ],
        "portals": [("Zonaprop", "https://www.zonaprop.com.ar"), ("Argenprop", "https://www.argenprop.com"), ("Mercado Libre", "https://inmuebles.mercadolibre.com.ar")],
    },
    "PY": {
        "name": "Paraguay",
        "costs": (2, 5),
        "costs_note": "Sources conflict: one calculator gives about 1.9% for notary, registry and municipal fees; another source cites a 3% transfer tax. Get a written quote.",
        "access": "Non-residents can own property outright. Rural land near the borders is restricted for some nationalities.",
        "requirements": [
            ("Valid passport. Residency or a local company is not required.", True),
            ("Transfer by public deed before an escribano, then registration.", True),
            ("Law 2532/05: nationals of Argentina, Bolivia and Brazil, and companies they control, cannot own rural property within 50 km of the border without a government decree.", True),
        ],
        "advice": [
            ("Have the escribano obtain the certificate of condition of ownership and compare registry, cadastre and a survey on the ground.", False),
            ("Check that municipal property tax is paid and that the boundaries match the title.", False),
            ("Fees are customarily paid by the buyer but are negotiable. Put the split in writing.", True),
        ],
        "warnings": [
            ("Overlapping or duplicate titles occur, above all on rural land. Never skip the title study.", False),
            ("Land from the agrarian reform agency (INDERT, formerly IBR) cannot be sold to foreigners.", True),
            ("Contracts that break the border law are void, even if someone offers to arrange them.", True),
            ("Plots sold in instalments may stay in the developer's name until the last payment.", False),
        ],
        "sources": [
            ("Law 2532/05, Library of Congress", "https://www.bacn.gov.py/leyes-paraguayas/4025/ley-n-2532-establece-la-zona-de-seguridad-fronteriza-de-la-republica-del-paraguay"),
            ("Foreign buyers 2026", "https://www.riotimesonline.com/buying-property-paraguay-foreigners-2026/"),
            ("Deed cost calculator", "https://hacecuentas.com/py/calculadora-gastos-escritura-compraventa-inmueble-paraguay"),
        ],
        "portals": [("InfoCasas Paraguay", "https://www.infocasas.com.py"), ("Clasipar", "https://clasipar.paraguay.com")],
    },
    "UY": {
        "name": "Uruguay",
        "costs": (5, 10),
        "costs_note": "About 5–7% for transfer tax and escribano, plus an agent at about 3% + VAT. The 2% transfer tax is charged on the cadastral value, often below the price.",
        "access": "Foreigners have the same rights as citizens, without prior residence.",
        "requirements": [
            ("Passport, and a public deed before an escribano.", False),
            ("The purchase can be made remotely with a notarised power of attorney.", True),
            ("Buyer's transfer tax (ITP): 2% of the cadastral value.", True),
            ("Proof of the origin of the funds.", False),
        ],
        "advice": [
            ("The buyer normally chooses the escribano. Ask for registry certificates on the property and on the seller before you commit.", False),
            ("Fees are a reference tariff. Negotiate them in writing; estimates run from 2.5% to 4.2% including charges.", True),
            ("Check monthly common charges and local property taxes, which are high for the region.", False),
        ],
        "warnings": [
            ("Older articles quote 3.5 million UI for tax residence through property. For residence from 2026, new rules cite more than 12.5 million UI (about USD 2 million).", True),
            ("Tax residence and legal residence are separate procedures. Buying grants neither automatically.", True),
            ("Unpaid building contributions (BPS) and unregistered extensions can block the deed.", False),
        ],
        "sources": [
            ("Buyer cost calculator", "https://hacecuentas.com/uy/calculadora-gastos-compraventa-inmueble-uruguay"),
            ("Tax system 2026, Uruguay XXI", "https://www.uruguayxxi.gub.uy/es/quiero-invertir/guias-inversor/sistema-tributario-2026/descarga/"),
            ("Tax residence changes 2026", "https://www.forvismazars.com/uy/es/insights/nuestras-publicaciones/impuestos/uruguay-2026-residencia-fiscal-e-inversores"),
        ],
        "portals": [("InfoCasas", "https://www.infocasas.com.uy"), ("Gallito", "https://www.gallito.com.uy"), ("Mercado Libre", "https://listado.mercadolibre.com.uy/inmuebles/")],
    },
    "PA": {
        "name": "Panama",
        "costs": (2, 5),
        "costs_note": "Unconfirmed estimate for lawyer, notary and registry. The 2% transfer tax (ITBI) is legally the seller's.",
        "access": "Foreigners can own titled property, except within 10 km of the borders.",
        "requirements": [
            ("Passport. Residence is not needed to buy titled property.", True),
            ("The property must have a finca number in the Public Registry.", True),
            ("Not within 10 km of Costa Rica or Colombia. A Panamanian company does not get around this.", True),
        ],
        "advice": [
            ("Hire your own lawyer to check the finca, liens, the survey plan and paid taxes and fees (paz y salvo).", False),
            ("Put the payment in escrow with a bank or trust company until registration is complete.", False),
            ("Law 546 of 2026 gives first sales of new homes an ITBI exemption on a first bracket up to USD 120,000. Ask whether it applies.", True),
        ],
        "warnings": [
            ("“Derecho posesorio” / “ROP” is possession, not registered ownership. It cannot be mortgaged and overlapping claims occur. Very cheap beach and island plots are often this.", True),
            ("A clause making you pay the seller's ITBI is void under Law 546 of 2026.", True),
            ("Ownership does not automatically give residence. Check investor visa thresholds with the immigration service.", True),
        ],
        "sources": [
            ("Law 546 of 2026 (ITBI)", "https://cdn.corprensa.com/la-prensa/uploads/2026/08/31/Ley%20546%202026%20mod%20ITBI.pdf"),
            ("Foreign buyer guide 2026", "https://www.expatden.com/panama/buying-property-panama-foreigner/"),
            ("Legal guide 2026", "https://www.relofirm.com/buying-property-in-panama/"),
        ],
        "portals": [("Encuentra24", "https://www.encuentra24.com/panama-es/bienes-raices-venta-de-propiedades"), ("Compreoalquile", "https://www.compreoalquile.com")],
    },
    "CO": {
        "name": "Colombia",
        "costs": (1.7, 3),
        "costs_note": "Estimates run from about 1.7% to 3% for the buyer: half the notary fee (about 0.54% in total), registration tax and registry fee.",
        "access": "Open to foreigners, except some formerly state-owned land in border areas.",
        "requirements": [
            ("Passport. No visa is needed to buy.", True),
            ("If you live abroad, the purchase counts as foreign investment. Bring the money through an authorised bank with an exchange declaration, which serves as registration with the central bank.", True),
            ("Public deed before a notary, then registration at the land registry office.", False),
        ],
        "advice": [
            ("Get a recent certificado de tradición y libertad. It shows the owner, mortgages, embargoes and false title.", True),
            ("Ask for no-debt certificates for property tax, betterment levy (valorización) and building administration.", False),
            ("Keep the exchange declaration. You need it to take the money out again and to support an investor visa.", False),
            ("The seller bears the withholding tax on the sale.", True),
            ("On San Andrés, owning a home does not let you live there: residence is controlled by the island's office (OCCRE).", False),
        ],
        "warnings": [
            ("Money brought in cash or through informal channels is not registered as investment.", False),
            ("“Falsa tradición” in the certificate means the seller does not have full ownership.", False),
            ("In former conflict areas, check land restitution claims before buying rural land.", False),
            ("A low price per m² often only reflects the estrato, the official 1 to 6 rating of the area. Compare homes of the same estrato; it also sets the utility rates.", False),
            ("Letting by the day (under 30 days): the building's rules must expressly allow tourist letting; silence is not enough. Ask for that page before you pay a deposit.", True),
            ("Letting by the day also needs an entry in the national tourism register (RNT) before the first guest. Without it the letting can be suspended; breaches can cost you the registration.", True),
            ("In Medellín the mayor signed a new land-use plan (Acuerdo 80 of 2026). It was reported to allow new tourist homes only in certain mixed-use zones. Check the address with the city before you buy.", True),
            ("Work out the purchase with rent by the month, and treat letting by the day as an extra that may be refused.", False),
        ],
        "sources": [
            ("Central bank: foreign investment", "https://www.banrep.gov.co/es/politica-monetaria-cambiaria/regulacion-operaciones-cambiarias/inversion-extranjera-colombia-colombiana-exterior"),
            ("Guide for foreign investors, July 2026", "https://www.asuntoslegales.com.co/analisis/daniel-pinzon-plazas-3691577/guia-para-el-inversionista-extranjero-que-quiere-hacer-negocios-inmobiliarios-en-colombia-4394141"),
            ("Medellín: rules for short lets", "https://www.medellin.gov.co/es/sala-de-prensa/noticias/normatividad-y-buenas-practicas-para-la-operacion-legal-de-viviendas-de-renta-corta-en-medellin/"),
            ("Tourist homes in shared buildings", "https://www.asuntoslegales.com.co/actualidad/conozca-los-requerimientos-legales-para-la-vivienda-turistica-en-propiedad-horizontal-3181623"),
            ("Medellín: new land-use plan signed", "https://www.medellin.gov.co/es/sala-de-prensa/noticias/el-alcalde-federico-gutierrez-sanciono-el-acuerdo-que-adopta-la-revision-de-mediano-plazo-del-pot-de-medellin/"),
            ("Medellín: tourist homes in the plan", "https://abceconomia.co/2026/11/04/cambios-al-pot-en-medellin-vivienda-turistica/"),
            ("Deed and registration costs, Bancolombia", "https://blog.bancolombia.com/educacion-financiera/gastos-escrituracion-registro-compra-vivienda-gcova"),
        ],
        "portals": [("Fincaraíz", "https://www.fincaraiz.com.co"), ("Ciencuadras", "https://www.ciencuadras.com"), ("Metrocuadrado", "https://www.metrocuadrado.com")],
    },
}
