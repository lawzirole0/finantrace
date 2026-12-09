NIGERIAN_STATES = [
    ('Abia', 'Abia'),
    ('Adamawa', 'Adamawa'),
    ('Akwa Ibom', 'Akwa Ibom'),
    ('Anambra', 'Anambra'),
    ('Bauchi', 'Bauchi'),
    ('Bayelsa', 'Bayelsa'),
    ('Benue', 'Benue'),
    ('Borno', 'Borno'),
    ('Cross River', 'Cross River'),
    ('Delta', 'Delta'),
    ('Ebonyi', 'Ebonyi'),
    ('Edo', 'Edo'),
    ('Ekiti', 'Ekiti'),
    ('Enugu', 'Enugu'),
    ('FCT Abuja', 'FCT Abuja'),
    ('Gombe', 'Gombe'),
    ('Imo', 'Imo'),
    ('Jigawa', 'Jigawa'),
    ('Kaduna', 'Kaduna'),
    ('Kano', 'Kano'),
    ('Katsina', 'Katsina'),
    ('Kebbi', 'Kebbi'),
    ('Kogi', 'Kogi'),
    ('Kwara', 'Kwara'),
    ('Lagos', 'Lagos'),
    ('Nasarawa', 'Nasarawa'),
    ('Niger', 'Niger'),
    ('Ogun', 'Ogun'),
    ('Ondo', 'Ondo'),
    ('Osun', 'Osun'),
    ('Oyo', 'Oyo'),
    ('Plateau', 'Plateau'),
    ('Rivers', 'Rivers'),
    ('Sokoto', 'Sokoto'),
    ('Taraba', 'Taraba'),
    ('Yobe', 'Yobe'),
    ('Zamfara', 'Zamfara'),
]

STATE_CODES = [code for code, _ in NIGERIAN_STATES]
STATE_LABELS = {code: label for code, label in NIGERIAN_STATES}

STATE_COORDS = {
    'Abia': (5.5249, 7.4915),
    'Adamawa': (9.2035, 12.4954),
    'Akwa Ibom': (5.0333, 7.9333),
    'Anambra': (6.2104, 7.0672),
    'Bauchi': (10.3103, 9.8439),
    'Bayelsa': (4.9247, 6.2643),
    'Benue': (7.7325, 8.5139),
    'Borno': (11.8333, 13.15),
    'Cross River': (4.9589, 8.3249),
    'Delta': (6.1976, 6.7307),
    'Ebonyi': (6.3249, 8.1137),
    'Edo': (6.3176, 5.6145),
    'Ekiti': (7.6211, 5.2214),
    'Enugu': (6.5244, 7.5182),
    'FCT Abuja': (9.0579, 7.4951),
    'Gombe': (10.2897, 11.1673),
    'Imo': (5.4836, 7.0333),
    'Jigawa': (11.7597, 9.3371),
    'Kaduna': (10.5264, 7.4388),
    'Kano': (12.0022, 8.592),
    'Katsina': (12.9908, 7.6008),
    'Kebbi': (12.452, 4.1995),
    'Kogi': (7.8025, 6.739),
    'Kwara': (8.4966, 4.5421),
    'Lagos': (6.6018, 3.3515),
    'Nasarawa': (8.4937, 8.5152),
    'Niger': (9.6152, 6.5478),
    'Ogun': (7.1507, 3.3452),
    'Ondo': (7.2571, 5.2058),
    'Osun': (7.7717, 4.5569),
    'Oyo': (7.3775, 3.947),
    'Plateau': (9.8965, 8.8583),
    'Rivers': (4.8156, 7.0498),
    'Sokoto': (13.0582, 5.2399),
    'Taraba': (8.893, 11.3596),
    'Yobe': (11.7471, 11.96),
    'Zamfara': (12.1625, 6.664),
}


def state_coords(state):
    """Return (lat, lng) for a state code's capital, or None."""
    return STATE_COORDS.get(state)

STATE_AREAS = {
    'Abia': ['Aba', 'Umuahia', 'Ohafia', 'Arochukwu', 'Bende', 'Isiala Ngwa', 'Osisioma', 'Ukwa', 'Abiriba'],
    'Adamawa': ['Yola', 'Mubi', 'Jimeta', 'Numan', 'Gombi', 'Mayo-Belwa', 'Michika', 'Hong', 'Ganye'],
    'Akwa Ibom': ['Uyo', 'Eket', 'Ikot Ekpene', 'Oron', 'Abak', 'Ukanafun', 'Ibeno', 'Ikot Abasi', 'Etinan'],
    'Anambra': ['Awka', 'Onitsha', 'Nnewi', 'Ekwulobia', 'Ihiala', 'Agulu', 'Ogidi', 'Oba', 'Otuocha'],
    'Bauchi': ['Bauchi', 'Azare', 'Misau', 'Darazo', 'Ningi', "Jama'are", 'Katagum', 'Alkaleri', 'Gamawa'],
    'Bayelsa': ['Yenagoa', 'Sagbama', 'Ogbia', 'Nembe', 'Brass', 'Ekeremor', 'Amassoma', 'Kaiama', 'Twon-Brass'],
    'Benue': ['Makurdi', 'Otukpo', 'Gboko', 'Katsina-Ala', 'Vandeikya', 'Adikpo', 'Ugbokolo', 'Otukpa', 'Zaki Biam'],
    'Borno': ['Maiduguri', 'Biu', 'Bama', 'Dikwa', 'Gwoza', 'Monguno', 'Konduga', 'Jere', 'Mafa'],
    'Cross River': ['Calabar', 'Ugep', 'Ikom', 'Obudu', 'Ogoja', 'Akamkpa', 'Odukpani', 'Bakassi', 'Ikom'],
    'Delta': ['Asaba', 'Warri', 'Sapele', 'Ughelli', 'Agbor', 'Oleh', 'Burutu', 'Bomadi', 'Ozoro', 'Kwale', 'Effurun'],
    'Ebonyi': ['Abakaliki', 'Afikpo', 'Onueke', 'Ishiagu', 'Nkalagu', 'Uburu', 'Ezzamgbo', 'Edda'],
    'Edo': ['Benin City', 'Auchi', 'Uromi', 'Ekpoma', 'Ubiaja', 'Irrua', 'Igueben', 'Okada', 'Igarra'],
    'Ekiti': ['Ado-Ekiti', 'Ikere-Ekiti', 'Efon-Alaaye', 'Ise-Ekiti', 'Oye-Ekiti', 'Aramoko', 'Ijero', 'Ikoro', 'Emure'],
    'Enugu': ['Enugu', 'Nsukka', 'Agbani', 'Oji River', 'Udi', 'Enugu-Ezike', 'Awgu', 'Ezeagu', 'Nike'],
    'FCT Abuja': ['Abuja', 'Gwagwalada', 'Bwari', 'Kuje', 'Kubwa', 'Karu', 'Nyanya', 'Lugbe', 'Garki', 'Wuse', 'Maitama', 'Asokoro', 'Jabi'],
    'Gombe': ['Gombe', 'Kaltungo', 'Billiri', 'Dukku', 'Nafada', 'Bajoga', 'Pindiga', 'Deba', 'Yamaltu'],
    'Imo': ['Owerri', 'Orlu', 'Okigwe', 'Oguta', 'Mbaise', 'Nkwerre', 'Ehime Mbano', 'Isu', 'Ngor Okpala'],
    'Jigawa': ['Dutse', 'Hadejia', 'Gumel', 'Birnin Kudu', 'Kazaure', 'Ringim', 'Gwaram', 'Babura', 'Auyo'],
    'Kaduna': ['Kaduna', 'Zaria', 'Kafanchan', 'Birnin Gwari', 'Saminaka', 'Kagoro', 'Jaba', 'Sabon Gari', 'Giwa'],
    'Kano': ['Kano', 'Fagge', 'Dala', 'Nasarawa', 'Gwale', 'Tarauni', 'Rano', 'Bichi', 'Gaya', 'Wudil', 'Kumbotso'],
    'Katsina': ['Katsina', 'Daura', 'Funtua', 'Malumfashi', 'Dutsin-Ma', 'Kankia', 'Mashi', 'Bakori', 'Funtua'],
    'Kebbi': ['Birnin Kebbi', 'Argungu', 'Yauri', 'Jega', 'Zuru', 'Kamba', 'Kalgo', 'Bunza', 'Sakaba'],
    'Kogi': ['Lokoja', 'Okene', 'Idah', 'Kabba', 'Ankpa', 'Dekina', 'Anyigba', 'Ajaokuta', 'Mopa'],
    'Kwara': ['Ilorin', 'Offa', 'Lafiagi', 'Share', 'Omu-Aran', 'Kaiama', 'Patigi', 'Ilorin South', 'Ilorin East'],
    'Lagos': ['Ikeja', 'Yaba', 'Surulere', 'Lekki', 'Victoria Island', 'Oshodi', 'Agege', 'Alimosho', 'Mushin', 'Gbagada', 'Ketu', 'Maryland', 'Badagry', 'Ikorodu', 'Epe', 'Eti-Osa', 'Somolu', 'Ajeromi', 'Amuwo-Odofin', 'Kosofe', 'Apapa', 'Ajah', 'Ikoyi', 'Egbeda'],
    'Nasarawa': ['Lafia', 'Akwanga', 'Keffi', 'Nasarawa', 'Karu', 'Doma', 'Awe', 'Toto', 'Kokona'],
    'Niger': ['Minna', 'Bida', 'Kontagora', 'Suleja', 'Mokwa', 'New Bussa', 'Lapai', 'Zungeru', 'Agwara', 'Rijau'],
    'Ogun': ['Abeokuta', 'Ijebu Ode', 'Sagamu', 'Sango Ota', 'Ilaro', 'Ijebu Igbo', 'Iperu', 'Ota', 'Aiyetoro', 'Igbeba'],
    'Ondo': ['Akure', 'Ondo City', 'Okitipupa', 'Owo', 'Ore', 'Ikare', 'Idanre', 'Igbokoda', 'Ilaje'],
    'Osun': ['Osogbo', 'Ile-Ife', 'Ilesa', 'Ede', 'Ila Orangun', 'Iwo', 'Ejigbo', 'Ikirun', 'Gbongan'],
    'Oyo': ['Ibadan', 'Oyo Town', 'Ogbomoso', 'Iseyin', 'Okeho', 'Shaki', 'Igboho', 'Apata', 'Challenge', 'Mokola'],
    'Plateau': ['Jos', 'Bukuru', 'Pankshin', 'Barkin Ladi', 'Shendam', 'Vom', 'Langtang', 'Mangu', 'Riyom'],
    'Rivers': ['Port Harcourt', 'Obigbo', 'Bonny', 'Bori', 'Ahoada', 'Degema', 'Omoku', 'Eleme', 'Rumuokwuta', 'Oyigbo'],
    'Sokoto': ['Sokoto', 'Wamako', 'Gwadabawa', 'Tambuwal', 'Binji', 'Rabah', 'Goronyo', 'Sabon Birni', 'Illela'],
    'Taraba': ['Jalingo', 'Wukari', 'Bali', 'Serti', 'Takum', 'Ibi', 'Karim Lamido', 'Lau', 'Gembu'],
    'Yobe': ['Damaturu', 'Potiskum', 'Gashua', 'Nguru', 'Geidam', 'Buni Yadi', 'Fika', 'Gujba', 'Bade'],
    'Zamfara': ['Gusau', 'Kaura Namoda', 'Talata Mafara', 'Anka', 'Bukkuyum', 'Bungudu', 'Zurmi', 'Maru', 'Gumi'],
}


def areas_for_state(state):
    """Return the canonical list of areas for a given state code."""
    return STATE_AREAS.get(state, [])


def area_in_state(state, area):
    """Return True if area is a known area within state."""
    return area in areas_for_state(state)


FEDERAL_MINIMUM_WAGE = 70_000

MINIMUM_WAGES = {
    'Akwa Ibom': 80_000,
    'Bayelsa': 80_000,
    'Benue': 75_000,
    'Delta': 77_000,
    'Ebonyi': 90_000,
    'Enugu': 80_000,
    'Imo': 104_000,
    'Lagos': 85_000,
    'Niger': 80_000,
    'Ogun': 77_000,
    'Osun': 75_000,
    'Rivers': 85_000,
}


def minimum_wage_for(state):
    """Return the monthly minimum wage (naira) for a state code."""
    return MINIMUM_WAGES.get(state, FEDERAL_MINIMUM_WAGE)
