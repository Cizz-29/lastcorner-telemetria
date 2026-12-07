"""Nomi italiani dei Gran Premi: id F1DB -> (indirizzo, nome breve, nome completo).

L'indirizzo finisce nelle pagine del sito (/formula-1/statistiche/gran-premi/<indirizzo>):
non cambiarlo dopo la pubblicazione senza un redirect.
"""

GP_IT = {
    '70th-anniversary': ('70-anniversario', '70° Anniversario', 'GP del 70° Anniversario'),
    'abu-dhabi': ('abu-dhabi', 'Abu Dhabi', 'GP di Abu Dhabi'),
    'argentina': ('argentina', 'Argentina', "GP d'Argentina"),
    'australia': ('australia', 'Australia', "GP d'Australia"),
    'austria': ('austria', 'Austria', "GP d'Austria"),
    'azerbaijan': ('azerbaigian', 'Azerbaigian', "GP dell'Azerbaigian"),
    'bahrain': ('bahrain', 'Bahrain', 'GP del Bahrain'),
    'barcelona-catalunya': ('barcellona', 'Barcellona', 'GP di Barcellona-Catalogna'),
    'belgium': ('belgio', 'Belgio', 'GP del Belgio'),
    'brazil': ('brasile', 'Brasile', 'GP del Brasile'),
    'caesars-palace': ('caesars-palace', 'Caesars Palace', 'GP del Caesars Palace'),
    'canada': ('canada', 'Canada', 'GP del Canada'),
    'china': ('cina', 'Cina', 'GP di Cina'),
    'dallas': ('dallas', 'Dallas', 'GP di Dallas'),
    'detroit': ('detroit', 'Detroit', 'GP di Detroit'),
    'eifel': ('eifel', 'Eifel', "GP dell'Eifel"),
    'emilia-romagna': ('emilia-romagna', 'Emilia-Romagna', "GP dell'Emilia-Romagna"),
    'europe': ('europa', 'Europa', "GP d'Europa"),
    'france': ('francia', 'Francia', 'GP di Francia'),
    'germany': ('germania', 'Germania', 'GP di Germania'),
    'great-britain': ('gran-bretagna', 'Gran Bretagna', 'GP di Gran Bretagna'),
    'hungary': ('ungheria', 'Ungheria', "GP d'Ungheria"),
    'india': ('india', 'India', "GP dell'India"),
    'indianapolis': ('500-miglia-indianapolis', 'Indianapolis', '500 Miglia di Indianapolis'),
    'italy': ('italia', 'Italia', "GP d'Italia"),
    'japan': ('giappone', 'Giappone', 'GP del Giappone'),
    'korea': ('corea', 'Corea', 'GP di Corea'),
    'las-vegas': ('las-vegas', 'Las Vegas', 'GP di Las Vegas'),
    'luxembourg': ('lussemburgo', 'Lussemburgo', 'GP del Lussemburgo'),
    'malaysia': ('malesia', 'Malesia', 'GP della Malesia'),
    'mexico': ('messico', 'Messico', 'GP del Messico'),
    'miami': ('miami', 'Miami', 'GP di Miami'),
    'monaco': ('monaco', 'Monaco', 'GP di Monaco'),
    'morocco': ('marocco', 'Marocco', 'GP del Marocco'),
    'netherlands': ('olanda', 'Olanda', "GP d'Olanda"),
    'pacific': ('pacifico', 'Pacifico', 'GP del Pacifico'),
    'pescara': ('pescara', 'Pescara', 'GP di Pescara'),
    'portugal': ('portogallo', 'Portogallo', 'GP del Portogallo'),
    'qatar': ('qatar', 'Qatar', 'GP del Qatar'),
    'russia': ('russia', 'Russia', 'GP di Russia'),
    'sakhir': ('sakhir', 'Sakhir', 'GP di Sakhir'),
    'san-marino': ('san-marino', 'San Marino', 'GP di San Marino'),
    'sao-paulo': ('san-paolo', 'San Paolo', 'GP di San Paolo'),
    'saudi-arabia': ('arabia-saudita', 'Arabia Saudita', "GP dell'Arabia Saudita"),
    'singapore': ('singapore', 'Singapore', 'GP di Singapore'),
    'south-africa': ('sudafrica', 'Sudafrica', 'GP del Sudafrica'),
    'spain': ('spagna', 'Spagna', 'GP di Spagna'),
    'styria': ('stiria', 'Stiria', 'GP di Stiria'),
    'sweden': ('svezia', 'Svezia', 'GP di Svezia'),
    'switzerland': ('svizzera', 'Svizzera', 'GP di Svizzera'),
    'turkey': ('turchia', 'Turchia', 'GP di Turchia'),
    'tuscany': ('toscana', 'Toscana', 'GP di Toscana'),
    'united-states-west': ('stati-uniti-ovest', 'Stati Uniti Ovest', 'GP degli Stati Uniti Ovest'),
    'united-states': ('stati-uniti', 'Stati Uniti', 'GP degli Stati Uniti'),
}


def gp_it(gp_id):
    """Nome italiano di un Gran Premio; per un GP nuovo non ancora in tabella usa l'id F1DB."""
    if gp_id in GP_IT:
        return GP_IT[gp_id]
    nome = gp_id.replace('-', ' ').title()
    return (gp_id, nome, f'GP {nome}')
