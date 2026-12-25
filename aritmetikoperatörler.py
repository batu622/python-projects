sayi1 = int(input("Birinci sayıyı giriniz: "))
sayi2 = int(input("İkinci sayıyı giriniz: "))

#Aritmetik operatörlerin incelenmesi
normal_bolme = 10 / 4
taban_bolme = 10 // 4
kalan_bulma = 10 % 4
print("Normal Bölme Sonucu: ", normal_bolme)
print("Taban Bölme Sonucu: ", taban_bolme)
print("Kalan Sonucu: ", kalan_bulma)

#Çoklu koşul denetimi (and ve or operatörlerinin davranışı)
kosul_ve = (sayi1 > 10) and (sayi2 < 15)
kosul_veya = (sayi1 > 10) or (sayi2 < 15)
kosul_degil = not(sayi1==sayi2)
print("ve (and) Koşul çıktısı:,", kosul_ve)
print("veya (or) Koşul çıktısı:,", kosul_veya)
print("değil (not) Koşul çıktısı:,", kosul_degil) 
