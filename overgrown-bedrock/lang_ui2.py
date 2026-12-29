K2 = "hordes hwarn hcome research rdone start missing requires near complete nfiber nore".split()
T2 = {
'en_US': "Hordes|The forest has gone silent... a large horde is gathering.|A horde is coming!|Research|Researched|Research|Specimens missing|Requires: %s|Needed nearby: %s|Research complete: %s|Twisting Fiber|Studying Fungal Ore",
'pt_BR': "Hordas|A floresta ficou em silêncio... uma grande horda está se juntando.|Uma horda está chegando!|Pesquisa|Pesquisado|Pesquisar|Faltam espécimes|Requer: %s|Precisa por perto: %s|Pesquisa concluída: %s|Fibra Retorcida|Estudo do Minério Fúngico",
'es_ES': "Hordas|El bosque ha enmudecido... una gran horda se está reuniendo.|¡Se acerca una horda!|Investigación|Investigado|Investigar|Faltan especímenes|Requiere: %s|Necesario cerca: %s|Investigación completada: %s|Fibra Retorcida|Estudio del Mineral Fúngico",
'fr_FR': "Hordes|La forêt s'est tue... une grande horde se rassemble.|Une horde arrive !|Recherche|Étudié|Étudier|Spécimens manquants|Requiert : %s|Nécessaire à proximité : %s|Recherche terminée : %s|Fibre torsadée|Étude du minerai fongique",
'de_DE': "Horden|Der Wald ist verstummt... eine große Horde sammelt sich.|Eine Horde kommt!|Forschung|Erforscht|Erforschen|Proben fehlen|Benötigt: %s|In der Nähe benötigt: %s|Forschung abgeschlossen: %s|Gedrehte Faser|Pilzerz untersuchen",
'it_IT': "Orde|La foresta è ammutolita... una grande orda si sta radunando.|Sta arrivando un'orda!|Ricerca|Ricercato|Ricerca|Campioni mancanti|Richiede: %s|Serve vicino: %s|Ricerca completata: %s|Fibra ritorta|Studio del minerale fungino",
'ja_JP': "群れ|森が静まり返った…大きな群れが集まっている。|群れが来る！|研究|研究済み|研究する|標本が足りません|必要: %s|近くに必要: %s|研究完了: %s|ねじれ繊維|菌鉱石の研究",
'ru_RU': "Орды|Лес затих... собирается большая орда.|Приближается орда!|Исследования|Изучено|Изучить|Не хватает образцов|Требуется: %s|Нужно рядом: %s|Исследование завершено: %s|Крученое волокно|Изучение грибной руды",
'zh_CN': "尸潮|森林陷入寂静……大批怪物正在聚集。|一波怪物来袭！|研究|已研究|开始研究|缺少样本|需要：%s|附近需要：%s|研究完成：%s|扭结纤维|研究真菌矿石",
'zh_TW': "屍潮|森林陷入寂靜……大批怪物正在聚集。|一波怪物來襲！|研究|已研究|開始研究|缺少樣本|需要：%s|附近需要：%s|研究完成：%s|扭結纖維|研究真菌礦石",
'ko_KR': "무리|숲이 조용해졌다... 거대한 무리가 모이고 있다.|무리가 몰려온다!|연구|연구 완료|연구하기|표본이 부족합니다|필요: %s|근처에 필요: %s|연구 완료: %s|꼬인 섬유|균류 광석 연구",
'nl_NL': "Hordes|Het bos is stil geworden... een grote horde verzamelt zich.|Er komt een horde!|Onderzoek|Onderzocht|Onderzoeken|Monsters ontbreken|Vereist: %s|Nodig in de buurt: %s|Onderzoek voltooid: %s|Gedraaide vezel|Schimmelerts onderzoeken",
'pl_PL': "Hordy|Las ucichł... zbiera się wielka horda.|Nadchodzi horda!|Badania|Zbadane|Zbadaj|Brakuje próbek|Wymaga: %s|Potrzebne w pobliżu: %s|Badanie ukończone: %s|Skręcone włókno|Badanie rudy grzybowej",
'tr_TR': "Sürüler|Orman sessizliğe büründü... büyük bir sürü toplanıyor.|Bir sürü geliyor!|Araştırma|Araştırıldı|Araştır|Örnekler eksik|Gerekli: %s|Yakında gerekli: %s|Araştırma tamamlandı: %s|Bükülü Lif|Mantar Cevherini İnceleme",
'id_ID': "Gerombolan|Hutan menjadi sunyi... gerombolan besar sedang berkumpul.|Gerombolan datang!|Penelitian|Sudah diteliti|Teliti|Spesimen kurang|Butuh: %s|Dibutuhkan di dekat: %s|Penelitian selesai: %s|Serat Pilin|Meneliti Bijih Jamur",
'sv_SE': "Horder|Skogen har tystnat... en stor hord samlas.|En hord är på väg!|Forskning|Utforskat|Forska|Prover saknas|Kräver: %s|Behövs i närheten: %s|Forskningen klar: %s|Tvinnad fiber|Studera svampmalm",
'da_DK': "Horder|Skoven er blevet stille... en stor horde samler sig.|En horde er på vej!|Forskning|Udforsket|Udforsk|Prøver mangler|Kræver: %s|Kræves i nærheden: %s|Forskning færdig: %s|Snoet fiber|Undersøgelse af svampemalm",
'nb_NO': "Horder|Skogen har blitt stille... en stor horde samler seg.|En horde er på vei!|Forskning|Utforsket|Forsk|Prøver mangler|Krever: %s|Trengs i nærheten: %s|Forskningen er ferdig: %s|Tvunnet fiber|Studere soppmalm",
'fi_FI': "Laumat|Metsä on hiljentynyt... suuri lauma kerääntyy.|Lauma on tulossa!|Tutkimus|Tutkittu|Tutki|Näytteitä puuttuu|Vaatii: %s|Tarvitaan lähelle: %s|Tutkimus valmis: %s|Kierrekuitu|Sienimalmin tutkiminen",
'cs_CZ': "Hordy|Les ztichl... shromažďuje se velká horda.|Blíží se horda!|Výzkum|Prozkoumáno|Zkoumat|Chybí vzorky|Vyžaduje: %s|Potřeba poblíž: %s|Výzkum dokončen: %s|Kroucené vlákno|Zkoumání houbové rudy",
'sk_SK': "Hordy|Les stíchol... zhromažďuje sa veľká horda.|Blíži sa horda!|Výskum|Preskúmané|Skúmať|Chýbajú vzorky|Vyžaduje: %s|Treba nablízku: %s|Výskum dokončený: %s|Krútené vlákno|Skúmanie hubovej rudy",
'hu_HU': "Hordák|Az erdő elcsendesedett... nagy horda gyülekezik.|Jön egy horda!|Kutatás|Kikutatva|Kutatás indítása|Hiányzó minták|Szükséges: %s|A közelben kell: %s|Kutatás kész: %s|Csavart rost|Gombaérc tanulmányozása",
'el_GR': "Ορδές|Το δάσος σώπασε... μια μεγάλη ορδή συγκεντρώνεται.|Έρχεται ορδή!|Έρευνα|Ερευνήθηκε|Έρευνα|Λείπουν δείγματα|Απαιτεί: %s|Χρειάζεται κοντά: %s|Η έρευνα ολοκληρώθηκε: %s|Στριφτή ίνα|Μελέτη μυκητιακού μεταλλεύματος",
'bg_BG': "Орди|Гората притихна... събира се голяма орда.|Идва орда!|Изследване|Изследвано|Изследвай|Липсват образци|Изисква: %s|Нужно наблизо: %s|Изследването завърши: %s|Усукано влакно|Изучаване на гъбна руда",
'uk_UA': "Орди|Ліс замовк... збирається велика орда.|Наближається орда!|Дослідження|Досліджено|Дослідити|Бракує зразків|Потрібно: %s|Потрібно поруч: %s|Дослідження завершено: %s|Кручене волокно|Вивчення грибної руди",
}
for a, b in (('en_GB', 'en_US'), ('es_MX', 'es_ES'), ('fr_CA', 'fr_FR'), ('pt_PT', 'pt_BR')): T2[a] = T2[b]

K3 = "unlocks lydist lypow stkon stkoff pumpinfo".split()
_T3 = """en_US|Unlocks: %s|Ley line: %s blocks away|Ley power: %s FE|Stake active: holds back the growth around it|Stake without power: place a Ley Pump within 24 blocks|The pump yields more the closer it is to a ley line. Leyflowers mark it.
pt_BR|Desbloqueia: %s|Linha ley: a %s blocos|Energia ley: %s FE|Estaca ligada: segura a vegetação ao redor|Estaca sem energia: coloque uma Bomba Ley a até 24 blocos|A bomba rende mais perto de uma linha ley. As Flores Ley marcam onde ela passa.
es_ES|Desbloquea: %s|Línea ley: a %s bloques|Energía ley: %s FE|Estaca activa: contiene la vegetación a su alrededor|Estaca sin energía: coloca una Bomba Ley a menos de 24 bloques|La bomba rinde más cerca de una línea ley. Las flores ley la señalan.
fr_FR|Débloque : %s|Ligne ley : à %s blocs|Énergie ley : %s FE|Pieu actif : il retient la végétation autour de lui|Pieu sans énergie : placez une pompe ley à 24 blocs maximum|La pompe produit plus près d'une ligne ley. Les fleurs ley la signalent.
de_DE|Schaltet frei: %s|Ley-Linie: %s Blöcke entfernt|Ley-Energie: %s FE|Pflock aktiv: hält den Bewuchs ringsum zurück|Pflock ohne Energie: stelle eine Ley-Pumpe in höchstens 24 Blöcken auf|Die Pumpe liefert nahe einer Ley-Linie mehr. Ley-Blumen zeigen sie an.
it_IT|Sblocca: %s|Linea ley: a %s blocchi|Energia ley: %s FE|Paletto attivo: trattiene la vegetazione intorno|Paletto senza energia: piazza una pompa ley entro 24 blocchi|La pompa rende di più vicino a una linea ley. I fiori ley la indicano.
ja_JP|解放: %s|レイライン: %sブロック先|レイ電力: %s FE|杭が作動中: 周囲の植生を抑えています|杭に電力がありません: 24ブロック以内にレイポンプを置いてください|ポンプはレイラインに近いほど多く発電します。レイの花が目印です。
ru_RU|Открывает: %s|Лей-линия: в %s блоках|Лей-энергия: %s FE|Кол активен: сдерживает поросль вокруг|Колу не хватает энергии: поставьте лей-насос не дальше 24 блоков|Чем ближе насос к лей-линии, тем больше он даёт. Её отмечают лей-цветы.
zh_CN|解锁：%s|地脉：距离%s格|地脉能量：%s FE|木桩运行中：阻挡周围的植被|木桩没有能量：请在24格内放置地脉泵|地脉泵越靠近地脉产量越高。地脉花标示其位置。
zh_TW|解鎖：%s|地脈：距離%s格|地脈能量：%s FE|木樁運作中：阻擋周圍的植被|木樁沒有能量：請在24格內放置地脈泵|地脈泵越靠近地脈產量越高。地脈花標示其位置。
ko_KR|잠금 해제: %s|레이 라인: %s블록 거리|레이 에너지: %s FE|말뚝 작동 중: 주변 식생을 막고 있습니다|말뚝에 전력이 없습니다: 24블록 안에 레이 펌프를 놓으세요|펌프는 레이 라인에 가까울수록 많이 생산합니다. 레이 꽃이 위치를 알려 줍니다.
nl_NL|Ontgrendelt: %s|Leylijn: %s blokken ver|Ley-energie: %s FE|Staak actief: houdt de begroeiing tegen|Staak zonder stroom: zet een ley-pomp binnen 24 blokken|De pomp levert meer dicht bij een leylijn. Leybloemen wijzen die aan.
pl_PL|Odblokowuje: %s|Linia ley: %s bloków stąd|Energia ley: %s FE|Pal aktywny: powstrzymuje roślinność wokół|Pal bez energii: postaw pompę ley w promieniu 24 bloków|Pompa daje więcej blisko linii ley. Kwiaty ley wskazują jej bieg.
tr_TR|Açar: %s|Ley hattı: %s blok uzakta|Ley enerjisi: %s FE|Kazık etkin: çevresindeki bitki örtüsünü tutuyor|Kazıkta güç yok: 24 blok içine bir Ley Pompası koy|Pompa ley hattına yakınken daha çok üretir. Ley çiçekleri hattı gösterir.
id_ID|Membuka: %s|Garis ley: %s blok lagi|Energi ley: %s FE|Pasak aktif: menahan tumbuhan di sekitarnya|Pasak tanpa daya: pasang Pompa Ley dalam 24 blok|Pompa menghasilkan lebih banyak dekat garis ley. Bunga ley menandainya.
sv_SE|Låser upp: %s|Leylinje: %s block bort|Leyenergi: %s FE|Pålen är aktiv: håller växtligheten borta|Pålen saknar ström: ställ en leypump inom 24 block|Pumpen ger mer nära en leylinje. Leyblommor visar var den går.
da_DK|Låser op: %s|Leylinje: %s blokke væk|Leyenergi: %s FE|Pælen er aktiv: holder bevoksningen tilbage|Pælen mangler strøm: sæt en leypumpe inden for 24 blokke|Pumpen giver mere tæt på en leylinje. Leyblomster viser den.
nb_NO|Låser opp: %s|Leylinje: %s blokker unna|Leyenergi: %s FE|Pålen er aktiv: holder bevoksningen tilbake|Pålen mangler strøm: sett en leypumpe innen 24 blokker|Pumpen gir mer nær en leylinje. Leyblomster viser den.
fi_FI|Avaa: %s|Ley-linja: %s lohkon päässä|Ley-energia: %s FE|Paalu toimii: pidättelee kasvustoa ympärillään|Paalulta puuttuu virta: aseta ley-pumppu 24 lohkon sisään|Pumppu tuottaa enemmän lähellä ley-linjaa. Ley-kukat näyttävät sen.
cs_CZ|Odemyká: %s|Ley linie: %s bloků daleko|Ley energie: %s FE|Kůl je aktivní: zadržuje porost okolo|Kůl nemá energii: postav ley pumpu do 24 bloků|Pumpa dává víc blízko ley linie. Ley květy ji označují.
sk_SK|Odomyká: %s|Ley línia: %s blokov ďaleko|Ley energia: %s FE|Kôl je aktívny: zadržiava porast okolo|Kôl nemá energiu: postav ley pumpu do 24 blokov|Pumpa dáva viac blízko ley línie. Ley kvety ju označujú.
hu_HU|Feloldja: %s|Ley-vonal: %s blokkra|Ley-energia: %s FE|A karó működik: visszatartja a növényzetet|A karónak nincs energiája: tegyél ley-szivattyút 24 blokkon belül|A szivattyú ley-vonal közelében többet termel. A ley-virágok jelzik.
el_GR|Ξεκλειδώνει: %s|Γραμμή ley: %s μπλοκ μακριά|Ενέργεια ley: %s FE|Ο πάσσαλος λειτουργεί: συγκρατεί τη βλάστηση γύρω του|Ο πάσσαλος δεν έχει ενέργεια: βάλε αντλία ley έως 24 μπλοκ μακριά|Η αντλία αποδίδει περισσότερο κοντά σε γραμμή ley. Τα άνθη ley τη δείχνουν.
bg_BG|Отключва: %s|Лей линия: на %s блока|Лей енергия: %s FE|Колът работи: задържа растителността наоколо|Колът няма енергия: сложете лей помпа до 24 блока|Помпата дава повече близо до лей линия. Лей цветята я показват.
uk_UA|Відкриває: %s|Лей-лінія: за %s блоків|Лей-енергія: %s FE|Кілок активний: стримує зарості довкола|Кілку бракує енергії: поставте лей-насос не далі 24 блоків|Насос дає більше біля лей-лінії. Її позначають лей-квіти."""
T3 = {l.split('|')[0]: l.split('|', 1)[1] for l in _T3.split('\n')}
for a, b in (('en_GB', 'en_US'), ('es_MX', 'es_ES'), ('fr_CA', 'fr_FR'), ('pt_PT', 'pt_BR')): T3[a] = T3[b]
K2 = K2 + K3; T2 = {l: v + '|' + T3[l] for l, v in T2.items()}
