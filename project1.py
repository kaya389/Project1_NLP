""" 
#############################
YAPTIKLARIM
özet:
    iki kelimeli kategori adları sorun yaratmadı "bilim ve teknoloji" yazılacaksa hatasız, biçim bozmadan yazıldı.
    kısa kategori adları modelin işine yaramadı 73ten 65'e düştü doğru kategori çıkarım
    model kategori için halisünasyonu gundem_14 için ekonomi diyerek yaptı. o sırada ondan kısa adlarla ("bilim ve teknoloji" değil "bilim") etiketlemesini istemiştik haberleri.
        ekonomi kendisine verilen kategori adı sınırlamasına dahil değildi
    Gerçek kategori	    4 alan, uzun    sadece kategori, uzun   sadece kategori, kısa
    bilim ve teknoloji	%55	            %75	                    %55
    dünya	            %80	            %85	                    %90
    emek - sermaye	    %65	            %75	                    %35
    gündem	            %85	            %50	                    %70
    kültür sanat	    %95	            %80	                    %75
    Uzun adlar 8 puan daha iyi sonuç verdi ve fark tutarlı bir yönde. Ancak 100 haberlik örneklemde bu fark istatistiksel olarak anlamlı değil (p = 0,115).
    aynı haberleri aynı sıra ile verdikçe temp = 0 olduğu sürece gelen cevaplar arasında bir fark bulunmuyor ancak temp 0.8'e çıkarılınca fark ortaya çıkıyor farklı cevaplarda
        ayrıca temp 0.8 ike "kurumlar yer sayılmaz" ilkesi her seferinde ihlal edilerek BM yer listelerine yazılıyor
    yalnızca kategori istendiğinde McNemar p = 0.629 çıkıyor yani şansa bağlı ve çok görevli yapı daha doğru sonuç verir her zaman diyemeyiz.
        çıktı 95 token -> 15 token
        süre -> 1/2
        4 alanı 4 ayrı istekle sorsan 4*1/2 = 2 çıkardı biz zaten 1 sürede 4'ünü de alabiliyoruz.
        tek görev hata dağılımını değiştirdi, normalde 4 görevli iken "gündem" torba kategori idi ancak tek görevli iken hatalar daha eşit dağılıyor
manşet kısımlarını haber metninin içine dahil ettim, metin içerisinde web site klasiği tekrar tekrar
    söylenen cümleler var. paragraflar arasındaki bir satırlık boşlukkları sildim
kategori 5 x 20
datasetin hazırlanması:
    news_dataset.txt diye bi not defteri oluşturdum ve içine 5 ayrı kategoriden 20'şer haber koydum. genel olarak dosya yapısı "kategori11"..."2"..."...20"..."\nkategori21"..."" şeklinde, incelersen anlarsın. bu dosyada da şimdiye kadar birçok "website kalıntısı" metni sildim ve bilim ve teknoloji kategorisinin ilk 8 haberini doğru - istediğim formata getirdim. senden istediğim kalan 92 haberi de yine bu istediğim formata getirmen. formatın özellikleri: diğer haberlere sevk eden "web site kalıntısı" reklam linkleri metinlerinin silinmesi, "28.08.2026 , 17:11" gibi tarih ve saat bilgilerinin silinmesi, haber metninin yazarı genelde metnin altında yer alıyor o ismin silinmesi, paragraflar ve satırlar arasındaki boş satırların (enter yapılarak geçillmiş kısımların) silinmesi -yani satır ve paragraflar arasında hiçbir boşluk bulunmaması.-. senden istediğim yalnızca bu haber formatını söylediğim şekilde tüm dosyaya uygulaman -ilk 8 haber benim tarafımdan düzenlendi, onlar uygun formatta. (onlardan da kalan haberler hangi yapıda olmalı çıkarımları yapabilirsin.)
    cevap anahtarını claude'a hazırlattım ancak claude haber başlıklarını görebildi
haber başlıklarını ai için json oluştururken ekstra kolaylık sağlamasınlar diye sildim.
    silinen örnek başlık: Kuşatma sökmüyor: Çinli çip üreticisi kârını katladı, Apple Çin pazarı için Alibaba'ya el uzattı
qwen3.5 Türkçe LoRa yapılmış olan indir
    ollama run hf.co/yusufbaykaloglu/qwen3.5-4b-turkish-sft-gguf:Q4_K_M
qwen3.5 orijinal indir
    ollama run hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M
json isteyeceğimiz prompt türkçe olmalı, eğer promptu ingilizce verirsek model
    cevabı ingilizce verebilir (ABD yerine USA)
    sft modelinin farkı ancak bu şekilde çıkar
think: false yap
    hem uzun sürer hem de düşünce metni jsona bulaşabilir
temp: 0 tekrarlanabilir cevap istiyoruz.
format: json istemiyoruz çünkü amacımız zaten bozuk jsonları parse edebilmek
NUM_CTX = 8192  # The longest news item is approx. 6000 tokens. A smaller value cuts the text.
stream: False, Ollama tek tek ekrana akış halinde cevabı yazmasın, JSON bölük pörçük yazdırılmasın ekrana
benim script ollamaya geçmiş göndermediğinden ilk başta yaptığım 15-20'li test yüüznden model bir şey ezberlemeyecek
py runner.py --model tr --mode pilot sonrasında
    JSON,                                           ham hâliyle parse	0/15 = %0
    JSON,                                           ``` temizliğinden sonra parse	15/15 = %100
    4 anahtarın adları birebir doğru	            15/15 = %100
    kategori	                                    12/15 = %80
    başrol (kalev okulları === ist kalev okulları)  10/15 = %66,7
        gundem_19 model "Türkiye Komünist Partisi", anahtar "TKP"
            doğru sayarsan 11/15
        gundem_2'de model "İstanbul Cumhuriyet Başsavcılığı", anahtar "Sarıgül ailesi" 
            doğru sayılabilir 12/15
    yer, sırası dahil birebir	                    7/15 = %46,7
    yer, ilk eleman doğru	                        11/15 = %73,3
    yer, ortalama örtüşme (Jaccard)	                %71,1
    olumlu mu	                                    12/15 = %80
        neredeyse her habere false dedi model
    Ortalama süre	                                29,3 sn/haber                   (toplam 7,3 dk)
    gundem_14 için ekonomi yazdı kategoriye, izin verilen 5 değerden biri değil, talimat ihlali
py runner.py --model base --mode pilot sonrasında
    türkçe modelle birebir aynı metinleri, promptları ve haberleri (aynı sırayla) gördü
                                                        tr-sft          base    
    JSON, ham hâliyle parse	                            %0	            %100
    kategori	                                        %80	            %80
    izin verilen 5 değerin dışında kategori	            1 ("ekonomi")	0
    başrol (katı eşleşme)	                            %66,7	        %60
    başrol (TKP, EUFOR kısaltmaları doğru sayılırsa)	%73,3	        %73,3
    yer, sırası dahil birebir	                        %46,7	        %40
        fazladan yer ekleme kultur_sanat_1
        kultur_sanat_3 eksik
    yer, ilk eleman	                                    %73,3	        %66,7
    yer, ortalama örtüşme (Jaccard)	                    %71,1       	%64,4
    olumlu	                                            %80	            %86,7
    anahtardaki 5 true haberden bulduğu	                2	            3
    ortalama süre	                                    29,3 sn	        28,8 sn
    aradaki farkların hepsi 1 haberlik, ayrı olarak türkçe ince ayar modelin sadakatini bozmuş (yeni kategori uydurması, jsonların hepsini ``` şeklinde dönmesi)
        iki modelin uyumu
        olumlu	14/15 (%93)
        başrol	12/15 (%80)
        kategori	11/15 (%73)
        yer (birebir aynı liste)	10/15 (%67)
türkçe sft yapılanda json ```` için promptu düzeltmem lazım
Jaccard = ikisinde de olanların sayısı / ikisinden herhangi birinde olanların sayısı
system promptu girerken "ujhfjhfj." "ldfljkjlfkl." yazdığımdan iki metin.arasında.gibi bir durum çıkacak.
py runner.py --model base --mode full
    pilota ek olarak 
    JSON ilk denemede geçerli	                    %100 (temizlik gerekmedi, bozuk cevap yok)
    kategori	                                    %76
    başrol (katı eşleşme)	                        %61
    başrol (sadece yazım farkları doğru sayılırsa)	%67
    yer, sıra dahil birebir	                        %32
    yer, ilk eleman	                                %69
    yer, ortalama Jaccard	                        %67,5
    yer, precision / recall	                        %71,6 / %80,3
    olumlu	                                        %85
    Anahtardaki kategori	kategori	başrol	yer ilk eleman	yer Jaccard	| olumlu
    bilim ve teknoloji	    %55	        %70	    %85	            %65	        %90
    dünya	                %80	        %55	    %55	            %74	        %95
    emek - sermaye	        %65	        %45	    %75	            %77	        %70
    gündem	                %85	        %65	    %80	            %75	        %85
    kültür sanat	        %95	        %70	    %50             %46	        %85
    kategori
        izin verilen 5 kategori değeri dışında ya da yazım farkı gibi bir sonuç yok
        "gündem" diğer kategorileri de kapsıyor, 31 habere gündem demiş ama sadece 20 adet var
            24 hatanın 14'ü yanlışlıkla gündem denenler
            emek→gündem (6), bilim→gündem (5), bilim→dünya (3)
        bilim ve teknoloji %55 çünkü haberlerin içeriği genelde siyasi
    başrol
        yazım hatalarından kaynaklananlar
            "Sermaye Piyasası Kurulu" ile "SPK" (2 kez), "Yükseköğretim Kurulu" ile "YÖK", "Çin Ulusal Uzay İdaresi" ile "CNSA", "Birleşmiş Milletler" ile "BM Genel Kurulu" (2 kez)
            bunları sayarsan %68
            "birleşmiş milletler": "bm genel kurulu",
                #bm genel kurulu bm'nin bir alt kademesi
                #aynı kabul edersek oran 61'den 67'ye çıkar
        kurum yerine kişi ismi
            anthropic -> Dario Amodei
            aura portföy -> Emre Tezmen
            akp -> tayyip
            nida seramik -> ahmet mandıracı
        başrol değil yan aktör seçilmiş
            Patronların Ensesindeyiz Ağı (2 kez), İstanbul Cumhuriyet Başsavcılığı (2 kez)
        gerçekten yanlış olanlar:
            "Almanya" (dunya_14), "Devlet", "Emekçilerin Cumhuriyeti"
    yer
        model haber başına 2.7 yer yazmış, cevap anahtarında 2.4
        kurumlar yine yer sayılmış
            bm (6), nato(2), eu ve oecd ülkeleri
        türkiye listeye eklenmiyor
        5 haberde anahtarla model aynı yerleri içeriyor fakat sıralamalar farklı
        kültür - sanat kategorisindeki "deneme" türünde eserlerin içinde geçen yer adları aslında metinde örnek için kullanılıyor, bariz "olayın geçtiği yer" gibi bir durum yok
            %46
    olumlu mu
        22 true demiş, 18'i doğru
        anahtardaki 29 true'nun 11'i kaçmış
            5'i fon haberi, olumlu denilebilir mi bu haberlere?
                false etiketlenseler %90
        her habere false dese %71'di, sonuç %85
puanlama kısmı:
    Score one parsed answer. A broken answer (obj is None) gets zero for all fields.
    how many prompts get strict json after parsing?
        at results folder:
            all turkish sft answers were in ```json fold, after parsing all of them were strict jsons
            all base model answers were at strict json
py puanla.py results/base_full.jsonl --bozuklar
    ölçüt                                  base_full
    haber sayısı                                 100
    JSON ilk denemede geçerli                 100.0%
    JSON temizlenerek geçerli                   0.0%
    JSON kurtarılamadı                          0.0%
    kategori                                   76.0%
    başrol                                     67.0%
    yer: sıra dahil birebir                    32.0%
    yer: ilk eleman                            69.0%
    yer: ortalama Jaccard                      67.5%
    olumlu                                     85.0%
bilim ve teknoloji gibi iki kelimeli başlıklar / kategoriler kullanmak ne gibi sorunlar yaratır?
    iki başlık iç içe geçmiş olabilir
    tek bir istek isteseydim yani yalnızca sadece haberin kategorisini sorsaydım daha doğru olur muydu?
        tek bir alan istemek model dikkatini de toplayabilir ama diğer şeyleri bulurken dünya mı gündem mi sorusunun cevabının bulunmasına yardım da edebilir
        uzun etiket istendiğinde 76'dan 73'e düştü kategori precision:
            py ek_kosular.py kategori --etiket uzun
                sadece kategori buluyor
                ama uzun etiket halinde
                ölçüt                         base_kategori_uzun
                haber sayısı                                 100
                JSON ilk denemede geçerli                 100.0%
                JSON temizlenerek geçerli                   0.0%
                JSON kurtarılamadı                          0.0%
                kategori                                   73.0%
                başrol                                      7.0%
                yer: sıra dahil birebir                     2.0%
                yer: ilk eleman                             2.0%
                yer: ortalama Jaccard                       2.0%
                olumlu                                      0.0%
        kısa etiket istendiğinde 76'dan 32'ye düştü
            py ek_kosular.py kategori --etiket kisa
                ölçüt                         base_kategori_kisa
                haber sayısı                                 100
                JSON ilk denemede geçerli                 100.0%
                JSON temizlenerek geçerli                   0.0%
                JSON kurtarılamadı                          0.0%
                kategori                                   32.0%
                başrol                                      7.0%
                yer: sıra dahil birebir                     2.0%
                yer: ilk eleman                             2.0%
                yer: ortalama Jaccard                       2.0%
                olumlu                                      0.0%
        aynı soruyu defalarca sorunca farklı sıcaklıklarla
            py ek_kosular.py tekrar
                ölçüt                       base_tekrar_dunya_15
                haber sayısı                                  10
                JSON ilk denemede geçerli                 100.0%
                JSON temizlenerek geçerli                   0.0%
                JSON kurtarılamadı                          0.0%
                kategori                                   90.0%
                başrol                                     90.0%
                yer: sıra dahil birebir                     0.0%
                yer: ilk eleman                             0.0%
                yer: ortalama Jaccard                      65.0%
                olumlu                                    100.0%

py analiz.py
    ==============================================================================
    SORU 1: İki kelimeli kategori adları sorun yaratıyor mu?
    ==============================================================================
    koşu                            birebir doğru   biçim hoş görülürse   cevap türleri
    4 alan, uzun adlar                      76.0%                 76.0%   {'birebir': 100}
    sadece kategori, uzun adlar             73.0%                 73.0%   {'birebir': 100}
    sadece kategori, tek kelime             65.0%                 65.0%   {'birebir': 99, 'liste dışı': 1}
    4 alan, uzun adlar  (satır: doğru kategori, sütun: modelin cevabı)
                            bilim   dünya    emek  gündem  kültür   diğer   doğru
    bilim ve teknoloji        11       3       0       5       1       0   %55
    dünya                      1      16       1       2       0       0   %80
    emek - sermaye             1       0      13       6       0       0   %65
    gündem                     0       1       1      17       1       0   %85
    kültür sanat               0       0       0       1      19       0   %95
    sadece kategori, uzun adlar  (satır: doğru kategori, sütun: modelin cevabı)
                            bilim   dünya    emek  gündem  kültür   diğer   doğru
    bilim ve teknoloji        15       1       0       2       2       0   %75
    dünya                      1      17       0       2       0       0   %85
    emek - sermaye             1       2      15       2       0       0   %75
    gündem                     0       5       4      10       1       0   %50
    kültür sanat               0       0       0       4      16       0   %80
    sadece kategori, tek kelime  (satır: doğru kategori, sütun: modelin cevabı)
                            bilim   dünya    emek  gündem  kültür   diğer   doğru
    bilim ve teknoloji        11       4       0       3       2       0   %55
    dünya                      0      18       0       2       0       0   %90
    emek - sermaye             0       3       7      10       0       0   %35
    gündem                     0       5       0      14       0       1   %70
    kültür sanat               0       0       0       5      15       0   %75
    birebir yazılmayan cevaplar: gundem_14: 'ekonomi'
    Uzun ve tek kelimelik adlar, 100 ortak haber (biçim farkı hoş görülerek):
    sadece tek kelimede doğru: 6, sadece uzun adda doğru: 14, McNemar p = 0.115
    ==============================================================================
    SORU 2: Aynı haber iki kez sorulunca (dunya_15 ve dunya_16) ne oluyor?
    ==============================================================================
    base_full.jsonl: iki ham cevap birebir aynı mı? EVET
    base_kategori_uzun.jsonl: iki ham cevap birebir aynı mı? EVET
    base_kategori_kisa.jsonl: iki ham cevap birebir aynı mı? EVET
    Tekrarın puanlara etkisi (100 haber → dunya_16 çıkarılınca):
    kategori                 % 76.0 → % 75.8   (fark +0.2 puan)
    başrol                   % 67.0 → % 66.7   (fark +0.3 puan)
    yer: ilk eleman          % 69.0 → % 69.7   (fark -0.7 puan)
    yer: ortalama Jaccard    % 67.5 → % 67.5   (fark -0.0 puan)
    olumlu                   % 85.0 → % 84.8   (fark +0.2 puan)
    Tekrar testi: dunya_15 aynı prompt ile art arda gönderildi
    sıcaklık 0: 5 denemede 1 farklı ham cevap
        full koşudaki dunya_15 cevabıyla birebir aynı mı? EVET
    sıcaklık 0.8: 5 denemede 5 farklı ham cevap
        kategori: {'"dünya"': 4, '"gündem"': 1}
        haberin_başrolündeki_kurum_ya_da_kişi_ismi: {'null': 1, '"Mike Waltz"': 4}
        haberin_geçtiği_yer_ya_da_yerlerin_adı: {'["ABD", "BM", "Küba"]': 1, '["ABD", "Küba", "BM Genel Kurulu"]': 1, '["BM", "Washington", "ABD", "Küba"]': 1, '["ABD", "BM Genel Kurulu", "Küba"]': 1, '["ABD", "Küba", "BM"]': 1}
    ==============================================================================
    SORU 3: Sadece kategori sorulsaydı daha doğru olur muydu?
    ==============================================================================
    100 ortak haber, kategori birebir doğru:
    4 alan birlikte  % 76.0   JSON: {'ilk_denemede': 100}   ort. süre 34.1 sn, ort. çıktı 95 token
    sadece kategori  % 73.0   JSON: {'ilk_denemede': 100}   ort. süre 18.7 sn, ort. çıktı 15 token
    sadece tek görevde doğru: 7
    sadece 4 alanda doğru:    10
    McNemar p = 0.629  (0,05'ten küçükse fark tesadüfe bağlanamaz)
    bilim_teknoloji_10 4 alan: gündem                 tek görev: bilim ve teknoloji     anahtar: bilim ve teknoloji
    bilim_teknoloji_15 4 alan: gündem                 tek görev: bilim ve teknoloji     anahtar: bilim ve teknoloji
    bilim_teknoloji_18 4 alan: gündem                 tek görev: bilim ve teknoloji     anahtar: bilim ve teknoloji
    bilim_teknoloji_20 4 alan: dünya                  tek görev: bilim ve teknoloji     anahtar: bilim ve teknoloji
    dunya_7            4 alan: emek - sermaye         tek görev: dünya                  anahtar: dünya
    emek_sermaye_17    4 alan: gündem                 tek görev: emek - sermaye         anahtar: emek - sermaye
    emek_sermaye_3     4 alan: gündem                 tek görev: emek - sermaye         anahtar: emek - sermaye
    gundem_1           4 alan: gündem                 tek görev: emek - sermaye         anahtar: gündem
    gundem_11          4 alan: gündem                 tek görev: dünya                  anahtar: gündem
    gundem_18          4 alan: gündem                 tek görev: dünya                  anahtar: gündem
    gundem_2           4 alan: gündem                 tek görev: emek - sermaye         anahtar: gündem
    gundem_20          4 alan: gündem                 tek görev: emek - sermaye         anahtar: gündem
    gundem_5           4 alan: gündem                 tek görev: dünya                  anahtar: gündem
    gundem_9           4 alan: gündem                 tek görev: dünya                  anahtar: gündem
    kultur_sanat_15    4 alan: kültür sanat           tek görev: gündem                 anahtar: kültür sanat
    kultur_sanat_19    4 alan: kültür sanat           tek görev: gündem                 anahtar: kültür sanat
    kultur_sanat_6     4 alan: kültür sanat           tek görev: gündem                 anahtar: kültür sanat
dünya başlığının 15 ve 16. haberleri aynı, bu durumun deneyimi nasıl etkilediğini de gözlemlemeliyim.
    ikisi de bire bir aynı cevabı aldı, model üstünde modelin hafızasızlığından bir etkisi yok
"""