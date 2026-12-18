from dataclasses import dataclass
@dataclass
class Story:
 section:str
 slug:str
 image:str
 title:str
 deck:str
 story:str
 sources:list
 short:str=''
 long:str=''
 @property
 def url(self):return '/'+self.section+'/'+self.slug+'/'
 @property
 def duration(self):return max(1,round((len(self.story.split())+len(self.deck.split()))/175+.43))

A=[
Story('nauka','slonce-i-czarna-dziura','hero','Co by było, gdyby Słońce zmieniło się w czarną dziurę?',
'Przez nieco ponad osiem minut wciąż widzielibyśmy Słońce. A kiedy zgasłoby ostatnie światło, Ziemia dalej krążyłaby po tej samej orbicie.',
"""Wyobraź sobie, że o dwunastej w południe ktoś ściska całe Słońce do rozmiarów małego miasta. W tym eksperymencie myślowym nic nie wyrzucamy w przestrzeń. Masa zostaje taka sama. Powstaje czarna dziura.

#Dwie różne rzeczy docierają do Ziemi
Najpierw przyjrzyjmy się światłu. Od Słońca do naszej planety jest średnio około 150 milionów kilometrów. Światło pokonuje w sekundę niemal 300 tysięcy kilometrów. Ostatnie promienie, które wyruszyły przed zmianą, potrzebują mniej więcej 500 sekund na dotarcie do Ziemi.

@light

Teraz grawitacja. Gdyby całą słoneczną masę skupić w znacznie mniejszej kuli, w miejscu, w którym znajduje się Ziemia, przyciąganie pozostałoby takie samo. Nasza planeta ma już prędkość potrzebną do ruchu po orbicie. Samo zmniejszenie centralnego obiektu nie odbiera jej tej prędkości.

#Kiedy zrobiłoby się ciemno?
Około 12.08 i 20 sekund ustałby bezpośredni dopływ światła słonecznego. Na Ziemi zaczęłoby się ochładzanie. Niemal cały znany nam łańcuch pokarmowy zależy od energii, którą organizmy przechwytują dzięki fotosyntezie. Brak światła byłby dla życia znacznie poważniejszy niż zmiana rozmiarów Słońca.

#Czy to może się wydarzyć?
Nasza gwiazda ma za małą masę, aby po wypaleniu paliwa zapaść się w czarną dziurę. Czeka ją etap czerwonego olbrzyma, a później pozostanie po niej biały karzeł. Świecący pierścień na ilustracji to typowy sposób przedstawiania gorącej materii wokół czarnej dziury. Samo zastąpienie Słońca czarną dziurą nie tworzy takiego dysku.""",
[('NASA Science','Dlaczego orbita Ziemi pozostałaby taka sama','https://science.nasa.gov/solar-system/10-questions-you-might-have-about-black-holes/'),('NASA Science','Odległość od Słońca i czas podróży światła','https://science.nasa.gov/mission/voyager/voyager-1/voyager-1-what-is-a-light-day/'),('NASA Science','Budowa i przyszłość Słońca','https://science.nasa.gov/sun/facts/')],'N01','N11'),
Story('fakty','polska-przy-stole-g20','flag','Czy Polska weszła do G20 na stałe?',
'Czterej kolejni gospodarze szczytów poparli udział Polski. O tym, w jakiej roli, rozstrzygają dwa słowa w deklaracji z Doral.',
"""16 grudnia 2026 roku w wywiadzie dla „Super Expressu” Karol Nawrocki potwierdził udział Polski w czterech kolejnych szczytach G20. Wspomniał o Wielkiej Brytanii, Korei, Meksyku i Arabii Saudyjskiej. Co konkretnie wynika z dokumentów szczytu?

#Najważniejszy fragment
W deklaracji z Doral, w akapicie o kolejnych gospodarzach, pojawia się sformułowanie „guest country”. Po polsku oznacza to państwo uczestniczące w roli gościa. Podmiotem tego zobowiązania są cztery państwa, które w kolejnych latach będą przewodniczyć pracom grupy. Zobowiązują się wspierać udział Polski w czasie własnej prezydencji.

@hosts

#Udział, poparcie i stałe miejsce
Te trzy pojęcia warto rozdzielić. Udział opisuje obecność delegacji na spotkaniu. Poparcie gospodarza mówi, kto deklaruje pomoc w jej zapewnieniu. Stałe członkostwo byłoby trwałą zmianą statusu kraju w grupie.

W tym przypadku prezydent mówił o udziale. Deklaracja precyzuje, że chodzi o poparcie dla obecności w charakterze gościa. W tym dokumencie nie ma postanowienia, które nadawałoby Polsce stałe członkostwo. Nie przesądza on również, co stanie się po 2030 roku.

#Jak sprawdzić to samodzielnie?
Otwórz angielski oryginał deklaracji, wyszukaj słowo „Poland” i przeczytaj cały akapit z nazwami gospodarzy. Sprawdź, kto składa deklarację, jaki czas obejmuje i jak określono rolę Polski. Następnie porównaj ten fragment ze słowami prezydenta. Tak można oddzielić treść obietnicy od interpretacji nagłówka.""",
[('Biały Dom','Deklaracja z Doral, akapit o kolejnych prezydencjach','https://www.whitehouse.gov/presidential-actions/2026/12/doral-declaration/'),('Kancelaria Prezydenta RP','Wywiad dla „Super Expressu” z 16 grudnia 2026 roku','https://www.prezydent.pl/aktualnosci/wypowiedzi-prezydenta-rp/wywiady/karol-nawrocki-o-udziale-w-szczycie-g20,134834')],'S01'),
Story('historia','dziesiec-dni-pazdziernika','papal','Gdzie zniknęło 10 dni października?',
'W Polsce po czwartku 4 października 1582 roku nastąpił piątek 15 października. Przez jedną noc zmienił się sposób liczenia dat.',
"""Gdyby ktoś zasnął wtedy w czwartek wieczorem, rano obudziłby się w piątek, jak w każdym innym tygodniu. Ale gdyby w pamiętniku zapisał następną datę, musiałby przeskoczyć od razu do piętnastego.

@calendar

#Dlaczego kalendarz się spóźniał?
Kalendarz juliański dodawał jeden dzień co cztery lata. Rok miał więc przeciętnie 365 dni i 6 godzin. To odrobinę więcej niż rok zwrotnikowy, od którego zależy powrót pór roku. Po mniej więcej 128 latach rozbieżność rosła do całej doby.

Po wielu stuleciach równonoc wiosenna wypadała w kalendarzu wyraźnie wcześniej, niż zakładano przy ustalaniu daty Wielkanocy. Reforma ogłoszona przez papieża Grzegorza XIII rozwiązywała dwa zadania. Trzeba było skorygować dotychczasową różnicę i sprawić, żeby błąd narastał znacznie wolniej.

#Który rok zasłużył na 29 lutego?
W kalendarzu gregoriańskim rok podzielny przez cztery jest zwykle przestępny. Wyjątkiem są pełne stulecia. Wśród nich dodatkowy dzień dostają tylko lata podzielne przez 400. Dlatego w 1900 roku luty miał 28 dni, a w 2000 roku miał ich 29.

Różne państwa przyjmowały reformę w różnym czasie. Polska należała do pierwszych. W Wielkiej Brytanii zmiana nastąpiła dopiero w 1752 roku. Dlatego historyk czytający list wysłany za granicę powinien sprawdzić, którego kalendarza używali autor i adresat.""",
[('Muzeum Historii Polski','Wprowadzenie w Polsce kalendarza gregoriańskiego','https://muzhp.pl/kalendarium/wprowadzenie-w-polsce-kalendarza-gregorianskiego'),('Grzegorz XIII','Pierwsza strona dokumentu Inter gravissimas z 1582 roku','https://commons.wikimedia.org/wiki/File:Inter_gravissimas.jpg')],'H02'),
Story('nauka','teleportacja-kwantowa','teleport','Co podróżuje podczas teleportacji kwantowej?',
'Dwa laboratoria, jedna splątana para i dwa zwyczajne bity. Z tych składników można zbudować protokół, który odtwarza stan kwantowy w innym miejscu.',
"""Alicja ma kubit w nieznanym stanie. Bob, który pracuje w drugim laboratorium, ma swój kubit. Chcemy, by po zakończeniu eksperymentu kubit Boba znalazł się w stanie, w którym na początku był kubit Alicji. Zwykła próba odczytania i przepisania całego stanu pojedynczego kubitu nie zadziała.

#Zasób wspólny dla obu laboratoriów
Najpierw Alicja i Bob dzielą między siebie parę splątanych kubitów. Jedna połowa pary trafia do Alicji, druga do Boba. Przygotowanie i dostarczenie tych kubitów wymaga fizycznych działań. W tej chwili można już rozpocząć właściwą procedurę.

Alicja wykonuje wspólny pomiar na dwóch kubitach, które ma u siebie. Możliwe są cztery wyniki. Każdy z nich można przekazać Bobowi za pomocą dwóch klasycznych bitów.

@bits

#Co robi odbiorca?
Po odebraniu wiadomości Bob wybiera jedną z czterech operacji. W jednym z wariantów nie musi robić już nic. W pozostałych koryguje swój kubit. Po tej operacji w idealnym eksperymencie ma stan wejściowy Alicji. Jej pomiar zniszczył pierwotny zapis tego stanu.

W tym tkwi ograniczenie, które odróżnia doświadczenie od filmowej teleportacji. Bob nie wie, jaki wynik otrzymała Alicja, dopóki nie dotrą do niego dwa klasyczne bity. Zwykła wiadomość nadal podlega ograniczeniu prędkości światła. A żaden człowiek ani przedmiot nie znika w jednym laboratorium, by pojawić się w drugim.""",
[('IBM Quantum Learning','Teleportacja kwantowa krok po kroku','https://quantum.cloud.ibm.com/learning/en/courses/basics-of-quantum-information/entanglement-in-action/quantum-teleportation'),('IBM Quantum Learning','Splątanie i przesyłanie stanu kwantowego','https://quantum.cloud.ibm.com/learning/en/courses/utility-scale-quantum-computing/teleportation')],'N02','N12'),
Story('fakty','srednia-i-mediana','wage','Kto naprawdę zarabia średnią krajową?',
'W pięcioosobowym zespole średnia wypłata może wynosić 10 tysięcy złotych, choć cztery osoby zarabiają mniej. Wystarczy jedna wysoka pensja.',
"""Wyobraź sobie, że w zespole pada propozycja podwyżki dla jednej osoby. Szef przekonuje, że po tej zmianie średnia pensja w firmie mocno wzrośnie. Ma rację. Ale co to oznacza dla osoby, która w uporządkowanym szeregu wypłat znajduje się dokładnie pośrodku?

#Przesuń jedną pensję
W naszym wymyślonym zespole pierwsze cztery osoby dostają miesięcznie 5, 6, 7 i 8 tysięcy złotych brutto. Piąta zarabia 24 tysiące. Łącznie to 50 tysięcy. Podziel tę kwotę przez pięć, a otrzymasz średnią równą 10 tysiącom złotych.

@pay

Trzecia osoba nadal zarabia 7 tysięcy. Przy pięciu uporządkowanych wypłatach jej pensja jest medianą. Zmiana najwyższej wypłaty w tym przykładzie przesuwa średnią, a mediana pozostaje na miejscu.

#Jak to wygląda w polskich danych?
W czerwcu 2026 roku mediana miesięcznych wynagrodzeń brutto w gospodarce narodowej wyniosła według GUS 7 574,76 zł. Połowa zatrudnionych objętych badaniem otrzymała wynagrodzenie nie wyższe od tej kwoty, a połowa nie niższe.

W podmiotach zatrudniających co najmniej tysiąc osób mediana wyniosła 8 700 zł. W tych, w których pracowało do dziewięciu osób, wyniosła 4 806 zł. Zestawienie pokazuje różnicę między grupami. Żeby ocenić, ile z niej wynika z wielkości firmy, trzeba byłoby porównać między innymi zawody i branże.

Warto jeszcze sprawdzić zakres badania. Średnia dla sektora przedsiębiorstw i mediana dla całej gospodarki narodowej dotyczą różnych zbiorowości. Porównywanie ich bez wyjaśnienia zaciera dwie osobne różnice.""",
[('Główny Urząd Statystyczny','Rozkład wynagrodzeń w gospodarce narodowej w czerwcu 2026 r.','https://publikacje.new.stat.gov.pl/portal-publikacje/rozklad-wynagrodzen-w-gospodarce-narodowej-w-czerwcu-2026-r')],'S03','D01'),
Story('historia','denominacja-zlotego','denom','Kiedy milion złotych zamienił się w sto?',
'W styczniu 1995 roku Polska skreśliła cztery zera. Przez następne dwa lata w sklepie można było płacić starymi i nowymi pieniędzmi.',
"""Otwierasz portfel i wyciągasz milion złotych. Po drugiej stronie lady ktoś podaje za to sto złotych w nowym banknocie. W Polsce od 1 stycznia 1995 roku te dwie kwoty oznaczały dokładnie tę samą wartość.

#Jeden przelicznik dla pieniędzy i cen
Ustawa o denominacji złotego ustaliła prostą zasadę. Jeden nowy złoty był równy dziesięciu tysiącom starych złotych. Zmieniła się jednostka, w której zapisywano ceny, płace i salda rachunków. Podziel dowolną kwotę przez dziesięć tysięcy i zobacz, jaki napis trafiłby na nową metkę.

@convert

Załóżmy, że bułka kosztowała 2 000 starych złotych. Po przeliczeniu jej cena to 20 groszy. Zarówno za milion starych złotych, jak i za sto nowych można by kupić 500 takich bułek. Sama operacja przeliczenia niczego tu nie zmienia. Podwyżka ceny byłaby osobnym zdarzeniem.

#Dwie daty, których nie warto mylić
Do końca 1996 roku stare złote można było nadal wydawać w sklepach. Kto miał w kieszeni wyłącznie stare pieniądze, mógł nimi zapłacić. Kto dostał już nowe, nie musiał przed zakupami wymieniać ich na stare.

Od 1 stycznia 1997 roku starymi złotymi nie dało się już płacić. Można je było jednak nadal wymienić w banku. Ta możliwość wygasła 31 grudnia 2010 roku. Stary milion odnaleziony dziś między stronami książki może zainteresować kolekcjonera, ale ustawowy przelicznik nie daje już prawa do wymiany w kasie.""",
[('Dziennik Ustaw','Ustawa z 7 lipca 1994 r. o denominacji złotego, art. 1, 2 i 4','https://eli.gov.pl/api/acts/DU/1994/386/text.html'),('Narodowy Bank Polski','Polskie banknoty i monety obiegowe','https://nbp.pl/wp-content/uploads/2022/08/FOLDER_monety_banknoty_2022_PL-KS_www.pdf#page=2')],'H01','H04'),
Story('nauka','czy-czas-plynie-szybciej','time','Dlaczego na górze czas płynie szybciej?',
'Zegar na najwyższym piętrze budynku może chodzić szybciej od identycznego zegara na parterze. Do sprawdzenia tego efektu fizykom wystarczył zaledwie milimetr.',
"""Połóż dwa idealne zegary obok siebie. Ustaw tę samą godzinę. Jeden zostaw na podłodze, a drugi przenieś piętro wyżej. Oba pozostają w spoczynku względem budynku. Po pewnym czasie porównujesz ich wskazania. Który zdążył odmierzyć więcej czasu?

#Wysokość ma znaczenie
W pobliżu powierzchni Ziemi wyżej położony zegar odmierzy nieco więcej czasu. Ogólna teoria względności pozwala oszacować tę różnicę. Dla małych zmian wysokości wystarczy wziąć przyspieszenie ziemskie, pomnożyć przez różnicę wysokości i podzielić przez kwadrat prędkości światła. Wynik mówi, jak wielka część mierzonego czasu odróżnia oba wskazania.

@altitude

Zwykły zegarek ma znacznie większe błędy niż efekt, którego szukamy. Wahnięcie temperatury albo drobna niedoskonałość mechanizmu wystarczyłyby, żeby go ukryć.

#Laboratorium w jednej chmurze atomów
W 2022 roku badacze z JILA opisali pomiar przeprowadzony wewnątrz maleńkiej chmury atomów strontu. Światło lasera pozwalało porównać, z jaką częstotliwością reagują atomy w różnych częściach tej samej próbki. Różnica wysokości była rzędu jednego milimetra. Nawet przy tak małej odległości dolna część próbki tykała odrobinę wolniej.

Efekt jest wzajemnie porównywalny dopiero dzięki zestawieniu dwóch wskazań. Dla osoby stojącej przy którymkolwiek z zegarów jej własna sekunda nadal trwa dokładnie sekundę.""",
[('NIST','Eksperyment w chmurze strontu w laboratorium JILA','https://www.nist.gov/news-events/news/2022/02/jila-atomic-clocks-measure-einsteins-general-relativity-millimeter-scale'),('NIST','Jak wysokość zmienia tempo upływu czasu','https://www.nist.gov/education/more-graphics-about-einsteins-general-relativity-and-your-age')],'','N13'),
Story('fakty','ile-wzrosly-ceny','ceny','Jak ceny mogą jednocześnie rosnąć i spadać?',
'W listopadzie 2026 roku GUS odnotował wzrost cen o 3,1 procent i spadek o 0,2 procent. Obie liczby dotyczą tego samego miesiąca.',
"""Załóżmy, że rok temu za koszyk zakupów trzeba było zapłacić 100 zł. Przez kolejnych jedenaście miesięcy koszyk drożał, ale w ostatnim miesiącu odrobinę potaniał. W porównaniu z październikiem widać spadek. W porównaniu z poprzednim listopadem nadal widać wzrost.

#Dwa punkty odniesienia
W komunikacie opublikowanym 15 grudnia Główny Urząd Statystyczny porównał ceny towarów i usług konsumpcyjnych z dwóch różnych okresów z poziomem z listopada 2026 roku. Zmiana roczna wyniosła plus 3,1 procent. Zmiana miesięczna wyniosła minus 0,2 procent.

@price

Obie wartości są zaokrąglone. Przykład koszyka pokazuje działanie procentów. Rzeczywisty wskaźnik obejmuje wiele grup wydatków, którym przypisano różne wagi, dlatego na konkretnym paragonie wynik może wyglądać zupełnie inaczej.

#Towary i usługi rozeszły się w przeciwnych kierunkach
W porównaniu z październikiem towary potaniały przeciętnie o 0,5 procent, a usługi podrożały o 0,4 procent. W skali roku obie grupy były droższe. Ceny towarów zwiększyły się o 2,3 procent, a usług o 5,3 procent.

Gdy następnym razem trafisz na nagłówek o spadku cen, sprawdź dwie rzeczy. Z którego miesiąca pochodzi punkt odniesienia? Czy zmalały ceny, czy tylko tempo, w jakim rosły? Wolniejszy wzrost wciąż oznacza, że trzeba zapłacić więcej.""",
[('Główny Urząd Statystyczny','Komunikat z 15 grudnia 2026 r. o listopadowych cenach towarów i usług','https://stat.gov.pl/kalendarium/15-12-2026.html')],'S02'),
Story('historia','warszawa-zmiana-czasu-1915','warsaw','Dlaczego Warszawa cofnęła zegary o 24 minuty?',
'W sierpniu 1915 roku Warszawa dwukrotnie przeżyła końcówkę tego samego wieczoru. Wskazówki przestawiono z północy na 23.36.',
"""Gdyby ktoś umówił się w Warszawie na 23.45 wieczorem 4 sierpnia 1915 roku, miałby wyjątkową możliwość. Mógłby zjawić się o wyznaczonej porze dwa razy. Wszystko za sprawą zmiany czasu, która przypadła dokładnie na granicę dwóch dat.

#Od czasu warszawskiego do środkowoeuropejskiego
Zanim Warszawa przyjęła czas środkowoeuropejski, używała jednolitego czasu warszawskiego. Oba systemy dzieliły 24 minuty. Według zestawienia zmian stref czasowych, kiedy 5 sierpnia miała wybić północ, zegary w mieście cofnięto do 23.36 dnia poprzedniego.

@warsaw

#Skąd taka nietypowa różnica?
Obrót o 360 stopni w ciągu 24 godzin słonecznych daje 15 stopni długości geograficznej na godzinę. Jeden stopień odpowiada więc czterem minutom. W środkowoeuropejskiej strefie punktem odniesienia jest południk 15 stopni długości wschodniej. Warszawa leży mniej więcej na południku 21 stopni. Sześć stopni różnicy razy cztery minuty daje właśnie 24 minuty.

Była to zmiana obowiązującego w mieście czasu standardowego. W polskich realiach dzisiejsza sezonowa zmiana zegarów przyzwyczaiła nas do pełnej godziny. Ten przykład z Warszawy przypomina, że wskazanie zegara zależy również od ustaleń, gdzie przebiega granica wspólnego czasu.""",
[('Time and Date','Warszawa w 1915 r. i przejście z WMT na CET','https://www.timeanddate.com/time/change/poland/warsaw?year=1915'),('Wielkopolska Biblioteka Cyfrowa','Archiwalny numer prasy z sierpnia 1915 roku','https://www.wbc.poznan.pl/Content/155380/PDF/Content.pdf#page=2')],'H03')
]

