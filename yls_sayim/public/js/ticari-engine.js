/* Furisan Ticari Pozisyon – Hesaplama Motoru
 * Excel çalışma kitabıyla aynı iş kurallarını uygular. HTML dashboard ve test (Node) tarafından ortak kullanılır.
 * compute(D, F, S) → sonuç nesnesi. D: veri tabloları, F: filtreler, S: senaryo ('Baz'|'Iyimser'|'Temkinli' veya nesne)
 */
(function (root) {
  'use strict';
  const num = v => (v === null || v === undefined || v === '' || isNaN(+v)) ? 0 : +v;
  const dt = s => s ? new Date(s + 'T00:00:00') : null;
  const ym = s => s ? s.slice(0, 7) : '';
  const sum = (a, f) => a.reduce((t, x) => t + num(f(x)), 0);
  const groupBy = (a, f) => a.reduce((m, x) => { const k = f(x); (m[k] = m[k] || []).push(x); return m; }, {});
  const div = (a, b) => (b ? a / b : null);
  const inList = (arr, v) => !arr || arr.length === 0 || arr.indexOf(v) >= 0;
  const addMonths = (p, n) => { let [y, m] = p.split('-').map(Number); m += n; y += Math.floor((m - 1) / 12); m = ((m - 1) % 12 + 12) % 12 + 1; return y + '-' + String(m).padStart(2, '0'); };

  function params(D) { const P = {}; (D.Parametreler || []).forEach(r => { P[r.Parametre] = isNaN(+r.Deger) || r.Deger === '' ? r.Deger : +r.Deger; }); return P; }
  function scenario(D, S) {
    if (S && typeof S === 'object') return S;
    const col = S === 'Iyimser' ? 'Iyimser' : S === 'Temkinli' ? 'Temkinli' : 'Baz';
    const o = {}; (D.Senaryo || []).forEach(r => { o[r.Parametre] = num(r[col]); }); o._ad = col; return o;
  }

  function compute(D, F, S) {
    F = F || {}; const P = params(D); const SC = scenario(D, S);
    const RAP = P.RaporTarihi;
    const dStart = F.dStart || P.DonemBaslangic, dEnd = F.dEnd || P.DonemBitis;
    const pStart = F.pStart || P.OncekiDonemBaslangic, pEnd = F.pEnd || P.OncekiDonemBitis;
    // ---- ana veriler
    const U = {}; (D.Urunler || []).forEach(r => U[r.UrunKodu] = Object.assign({}, r));
    (D.FiyatMaliyet || []).forEach(r => { const u = U[r.UrunKodu]; if (!u) return;
      u.refFiyat = num(r.GuncelSpotFiyatTLkg); u.listeFiyat = num(r.ListeFiyatTLkg);
      u.maliyet = (r.GercekMaliyetTLkg !== null && r.GercekMaliyetTLkg !== undefined && r.GercekMaliyetTLkg !== '') ? num(r.GercekMaliyetTLkg) : num(r.StdMaliyetTLkg);
      u.maliyetGercek = (r.GercekMaliyetTLkg !== null && r.GercekMaliyetTLkg !== undefined && r.GercekMaliyetTLkg !== '');
      u.hedefMarj = r.HedefMarj === null || r.HedefMarj === undefined ? P.HedefBrutMarj : num(r.HedefMarj); u.hedefFiyat = num(r.HedefFiyatTLkg); });
    const R = {}; (D.Receteler || []).forEach(r => R[r.UrunKodu] = r);
    (D.UretimPlani || []).forEach(p => { if (p.PlanMiktar !== undefined && p.PlanMiktar !== null && U[p.UrunKodu]) p.PlanKg = (p.Birim || U[p.UrunKodu].ERPBirim) === 'KİLOGRAM' ? num(p.PlanMiktar) : num(p.PlanMiktar) * num(U[p.UrunKodu].AmbalajKg); });
    const M = {}; (D.Musteriler || []).forEach(r => M[r.MusteriKodu] = r);
    const toKg = (code, q, unit) => { const u = U[code]; if (!u) return num(q); const un = unit || u.ERPBirim; return un === 'KİLOGRAM' ? num(q) : num(q) * num(u.AmbalajKg); };
    const cost = code => (U[code] ? num(U[code].maliyet) : 0);
    // filtre yardımcıları
    const urunOK = c => { const u = U[c] || {}; return inList(F.urun, c) && inList(F.urunGrubu, u.UrunGrubu); };
    const musOK = c => { const m = M[c] || {}; return inList(F.musteri, c) && inList(F.musteriGrubu, m.MusteriGrubu) && inList(F.sorumlu, m.SatisSorumlusu); };

    // ---- satışlar (tümü, rapor tarihine kadar)
    const satAll = (D.Satislar || []).filter(s => s.SevkTarihi <= RAP).map(s => {
      const q = (s.SevkMiktari !== null && s.SevkMiktari !== undefined && s.SevkMiktari !== '') ? num(s.SevkMiktari) - num(s.IadeMiktari) : num(s.NetMiktar);
      const k = toKg(s.UrunKodu, q, s.Birim); const c = k * cost(s.UrunKodu); const tl = num(s.NetTutar) * (num(s.Kur) || 1);
      return Object.assign({}, s, { NetMiktar: q, kg: k, tutar: tl, smm: c, bk: tl - c, ay: ym(s.SevkTarihi) });
    });
    const satF = (a, s0, s1) => a.filter(s => s.SevkTarihi >= s0 && s.SevkTarihi <= s1 && urunOK(s.UrunKodu) && musOK(s.MusteriKodu)
      && (!F.satisTipi || F.satisTipi === 'Tümü' || s.SatisTipi === F.satisTipi) && (!F.baglantiNo || (s.BaglantiSatirID || '').split('/')[0] === F.baglantiNo));
    const satD = satF(satAll, dStart, dEnd), satP = satF(satAll, pStart, pEnd);

    // ---- bağlantılar (pozisyon, tüm satırlar)
    const shipped = {}; satAll.forEach(s => { if (s.BaglantiSatirID) shipped[s.BaglantiSatirID] = (shipped[s.BaglantiSatirID] || 0) + num(s.NetMiktar); });
    const bagAll = (D.Baglantilar || []).map(b => {
      const net = num(b.SozlesmeMiktari) - num(b.IptalMiktari);
      const sevk = shipped[b.BaglantiSatirID] || 0; const ger = num(b.OncekiDonemSevk) + sevk;
      const acik = Math.max(0, net - ger); const fazla = Math.max(0, ger - net);
      const r = Object.assign({}, b, { netMiktar: net, sevkDonem: sevk, gerceklesen: ger, acik: acik, fazla: fazla,
        netKg: toKg(b.UrunKodu, net, b.Birim), gerKg: toKg(b.UrunKodu, ger, b.Birim), acikKg: toKg(b.UrunKodu, acik, b.Birim),
        tutar: net * num(b.BirimFiyat) * (num(b.Kur) || 1), gerTutar: ger * num(b.BirimFiyat) * (num(b.Kur) || 1), acikTutar: acik * num(b.BirimFiyat) * (num(b.Kur) || 1) });
      r.fiyatKg = div(r.tutar, r.netKg); r.oran = div(ger, net);
      r.durum = net <= 0 ? 'İptal' : acik <= 0 ? 'Tamamlandı' : (b.BitisTarihi && b.BitisTarihi < RAP ? 'Gecikmiş' : 'Açık');
      return r;
    }).sort((a, b) => num(a.TahsisSira) - num(b.TahsisSira));

    // ---- stok (sayım) ve tahsis (FIFO, tüm bağlantılar üzerinden)
    const stok = {}; Object.keys(U).forEach(c => stok[c] = { fiz: 0, bloke: 0, yas: { '0-30': 0, '31-60': 0, '61-90': 0, '90+': 0 } });
    (D.StokSayim || []).forEach(s => { const o = stok[s.UrunKodu] || (stok[s.UrunKodu] = { fiz: 0, bloke: 0, yas: { '0-30': 0, '31-60': 0, '61-90': 0, '90+': 0 } });
      const k = num(s.MiktarKg); o.fiz += k; if ((s.KaliteDurumu || 'Onaylı') !== 'Onaylı') o.bloke += k;
      const f = num(s.ERPBirimMiktar) ? k / num(s.ERPBirimMiktar) : 0; const YK = { '0-30': 'Yas0_30', '31-60': 'Yas31_60', '61-90': 'Yas61_90', '90+': 'Yas90p' }; ['0-30', '31-60', '61-90', '90+'].forEach(b => o.yas[b] += num(s[YK[b]] !== undefined ? s[YK[b]] : s['Yas_' + b]) * f); });
    Object.keys(stok).forEach(c => { const o = stok[c]; o.uygun = o.fiz - o.bloke; o.tahsis = 0; o.acik = 0; });
    const cum = {};
    bagAll.forEach(b => { const o = stok[b.UrunKodu] || { uygun: 0, tahsis: 0, acik: 0 }; const prev = cum[b.UrunKodu] || 0;
      b.tahsisKg = Math.max(0, Math.min(b.acikKg, o.uygun - prev)); b.acigiKg = b.acikKg - b.tahsisKg;
      cum[b.UrunKodu] = prev + b.acikKg; o.tahsis += b.tahsisKg; o.acik += b.acikKg; });
    Object.keys(stok).forEach(c => { const o = stok[c]; o.serbest = o.uygun - o.tahsis; o.acigi = Math.max(0, o.acik - o.uygun);
      o.deger = o.fiz * cost(c); });
    const bagF = bagAll.filter(b => urunOK(b.UrunKodu) && musOK(b.MusteriKodu) && (!F.baglantiNo || b.BaglantiNo === F.baglantiNo)
      && (!F.satisTipi || F.satisTipi === 'Tümü' || F.satisTipi === 'Bağlantılı'));
    const custFilter = (F.musteri && F.musteri.length) || (F.musteriGrubu && F.musteriGrubu.length) || (F.sorumlu && F.sorumlu.length) || F.baglantiNo;

    // ---- teslimat planı
    const B = {}; bagAll.forEach(b => B[b.BaglantiSatirID] = b);
    const planAll = (D.TeslimatPlani || []).map(t => { const b = B[t.BaglantiSatirID] || {}; const q = num(t.AcikMiktar);
      return Object.assign({}, t, { UrunKodu: b.UrunKodu, MusteriKodu: b.MusteriKodu, BaglantiNo: b.BaglantiNo, kg: toKg(b.UrunKodu, q, b.Birim), tutar: q * num(b.BirimFiyat) * (num(b.Kur) || 1) }); });
    const planF = planAll.filter(t => B[t.BaglantiSatirID] && bagF.indexOf(B[t.BaglantiSatirID]) >= 0 && (!F.teslimDonem || t.PlanDonem === F.teslimDonem));

    // ---- ürün pozisyonu
    const prodCodes = Object.keys(U).filter(urunOK);
    const horizon = Math.max(1, num(F.projAy || P.ProjeksiyonAy || 12));
    const m0 = addMonths(ym(RAP), 1); const months = []; for (let i = 0; i < horizon; i++) months.push(addMonths(m0, i));
    const upl = (D.UretimPlani || []).filter(p => months.indexOf(p.PlanDonem) >= 0);
    const planKgBy = groupBy(upl, p => p.UrunKodu);
    const dMonths = Math.max(1, monthsBetween(dStart, dEnd));
    const satAllBy = groupBy(satAll, s => s.UrunKodu);
    const ureBy = groupBy((D.UretimKayitlari || []).filter(p => p.UretimTarihi <= RAP).map(p => ({ UrunKodu: p.UrunKodu, kg: toKg(p.UrunKodu, p.UretilenMiktar, p.Birim) })), p => p.UrunKodu);
    const urunRows = prodCodes.map(c => {
      const u = U[c]; const st = stok[c] || {}; const bs = bagF.filter(b => b.UrunKodu === c); const sd = satD.filter(s => s.UrunKodu === c);
      const sb = sd.filter(s => s.SatisTipi === 'Bağlantılı'), ss = sd.filter(s => s.SatisTipi === 'Spot');
      const r = { UrunKodu: c, UrunAdi: u.UrunAdi, UrunGrubu: u.UrunGrubu,
        bagKg: sum(bs, b => b.netKg), bagTL: sum(bs, b => b.tutar), gerKg: sum(bs, b => b.gerKg), acikKg: sum(bs, b => b.acikKg), acikTL: sum(bs, b => b.acikTutar),
        satBagKg: sum(sb, s => s.kg), satBagTL: sum(sb, s => s.tutar), spotKg: sum(ss, s => s.kg), spotTL: sum(ss, s => s.tutar),
        satKg: sum(sd, s => s.kg), satTL: sum(sd, s => s.tutar), smm: sum(sd, s => s.smm),
        fizKg: st.fiz || 0, blokeKg: st.bloke || 0, tahsisKg: custFilter ? sum(bs, b => b.tahsisKg) : (st.tahsis || 0), serbestKg: st.serbest || 0,
        planKg: sum(planKgBy[c] || [], p => p.PlanKg), maliyet: cost(c), refFiyat: u.refFiyat, hedefMarj: u.hedefMarj,
        yas: st.yas || {} };
      r.acigiKg = custFilter ? sum(bs, b => b.acigiKg) : (st.acigi || 0);
      r.erpBirim = u.ERPBirim; r.kgF = u.ERPBirim === 'KİLOGRAM' ? 1 : (num(u.AmbalajKg) || 1); r.birimAd = u.ERPBirim === 'KİLOGRAM' ? 'kg' : 'adet';
      r.uretimKg = sum((ureBy[c] || []), p => p.kg); const allS = satAllBy[c] || []; const tk = sum(allS, s => s.kg);
      r.fiyatRef = tk ? sum(allS, s => s.tutar) / tk : (num(u.refFiyat) || 0);
      r.topSipKg = r.bagKg + r.spotKg; r.topSipTL = r.bagTL + r.spotTL; r.topSevkKg = r.gerKg + r.spotKg;
      r.gerOran = r.topSipKg ? r.topSevkKg / r.topSipKg : null; r.fark = r.fizKg - r.blokeKg - (custFilter ? sum(bs, b => b.acikKg) : (st.acik || 0));
      r.planSonrasiAcigiKg = Math.max(0, r.acigiKg - r.planKg);
      r.bk = r.satTL - r.smm; r.marj = div(r.bk, r.satTL); r.ortFiyat = div(r.satTL, r.satKg);
      r.bagFiyat = div(r.satBagTL, r.satBagKg); r.spotFiyat = div(r.spotTL, r.spotKg); r.sozFiyat = div(r.bagTL, r.bagKg);
      r.stokDeger = r.fizKg * r.maliyet; r.serbestDeger = r.serbestKg * r.maliyet; r.serbestSatisDeger = r.serbestKg * num(r.refFiyat);
      r.serbestBK = r.serbestSatisDeger - r.serbestDeger; r.beklenenBK = r.acikTL - r.acikKg * r.maliyet;
      r.aylikSpotKg = r.spotKg / dMonths; r.stokAy = r.aylikSpotKg > 0 ? r.serbestKg / r.aylikSpotKg : null;
      const rc = R[c] || {}; r.meyveIhtiyacKg = r.acigiKg * num(rc.MeyveKgPerKg) / (num(rc.Verim) || 1); r.sekerIhtiyacKg = r.acigiKg * num(rc.SekerKgPerKg);
      return r; });
    const urunAktif = urunRows.filter(r => r.bagKg || r.satKg || r.fizKg || r.uretimKg);

    // ---- müşteri pozisyonu
    const custCodes = Object.keys(M).filter(musOK);
    const satDby = groupBy(satD, s => s.MusteriKodu), satPby = groupBy(satP, s => s.MusteriKodu), bagBy = groupBy(bagF, b => b.MusteriKodu);
    const CO = {}; (D.CariOzet || []).forEach(r => CO[r.MusteriKodu] = r);
    const ymn = s => +s.slice(0, 4) * 100 + +s.slice(5, 7); const dn0 = ymn(dStart), dn1 = ymn(dEnd), pn0 = ymn(pStart), pn1 = ymn(pEnd);
    const fatBy = {}; (D.CariAylik || []).forEach(r => { const o = fatBy[r.MusteriKodu] = fatBy[r.MusteriKodu] || { d: 0, p: 0 }; const n = ymn(r.Donem);
      if (n >= dn0 && n <= dn1) o.d += num(r.FaturaKDVDahil); if (n >= pn0 && n <= pn1) o.p += num(r.FaturaKDVDahil); });
    const musRows = custCodes.map(c => { const m = M[c]; const sd = satDby[c] || [], sp = satPby[c] || [], bs = bagBy[c] || [];
      const r = { MusteriKodu: c, MusteriUnvani: m.MusteriUnvani, MusteriGrubu: m.MusteriGrubu, SatisSorumlusu: m.SatisSorumlusu, OdemeKosulu: m.OdemeKosulu, VadeGun: num(m.StandartVadeGun),
        bagKg: sum(bs, b => b.netKg), bagTL: sum(bs, b => b.tutar), gerKg: sum(bs, b => b.gerKg), acikKg: sum(bs, b => b.acikKg), acikTL: sum(bs, b => b.acikTutar),
        gecikKg: sum(bs.filter(b => b.durum === 'Gecikmiş'), b => b.acikKg), tahsisKg: sum(bs, b => b.tahsisKg), acigiKg: sum(bs, b => b.acigiKg),
        satBagKg: sum(sd.filter(s => s.SatisTipi === 'Bağlantılı'), s => s.kg), satBagTL: sum(sd.filter(s => s.SatisTipi === 'Bağlantılı'), s => s.tutar),
        spotKg: sum(sd.filter(s => s.SatisTipi === 'Spot'), s => s.kg), spotTL: sum(sd.filter(s => s.SatisTipi === 'Spot'), s => s.tutar),
        satKg: sum(sd, s => s.kg), satTL: sum(sd, s => s.tutar), smm: sum(sd, s => s.smm), oncKg: sum(sp, s => s.kg), oncTL: sum(sp, s => s.tutar),
        fatD: (fatBy[c] || {}).d || 0, fatP: (fatBy[c] || {}).p || 0, bakiye: CO[c] ? num(CO[c].AlacakTL) : 0, avans: CO[c] ? num(CO[c].AvansTL) : 0, vadeGecen: CO[c] ? num(CO[c].VadesiGecenTL) : 0, fatura2026: CO[c] ? num(CO[c].Fatura2026TL) : 0 };
      r.topSipKg = r.bagKg + r.spotKg; r.topSipTL = r.bagTL + r.spotTL; r.topSevkKg = r.gerKg + r.spotKg; r.gerOran = r.topSipKg ? r.topSevkKg / r.topSipKg : null;
      r.bk = r.satTL - r.smm; r.marj = div(r.bk, r.satTL); r.ortFiyat = div(r.satTL, r.satKg); r.degisim = r.fatP ? (r.fatD - r.fatP) / r.fatP : null;
      return r; }).filter(r => r.bagKg || r.satKg || r.oncKg || r.fatura2026);
    // ABC (dönem net satış)
    const abcBase = musRows.slice().sort((a, b) => b.satTL - a.satTL); const totS = sum(abcBase, r => r.satTL); let cm = 0;
    abcBase.forEach(r => { cm += r.satTL; const p = totS ? cm / totS : 1; r.payi = totS ? r.satTL / totS : 0; r.abc = !r.satTL ? '-' : (p - r.payi < 0.80 ? 'A' : p - r.payi < 0.95 ? 'B' : 'C'); });

    // ---- ticari pozisyon
    const pos = {};
    const tot = (a, f) => sum(a, f);
    pos.bag = { kg: tot(bagF, b => b.netKg), tl: tot(bagF, b => b.tutar) };
    pos.bagGer = { kg: tot(bagF, b => b.gerKg), tl: tot(bagF, b => b.gerTutar) };
    pos.bagSat = { kg: tot(satD.filter(s => s.SatisTipi === 'Bağlantılı'), s => s.kg), tl: tot(satD.filter(s => s.SatisTipi === 'Bağlantılı'), s => s.tutar) };
    pos.acik = { kg: tot(bagF, b => b.acikKg), tl: tot(bagF, b => b.acikTutar) };
    pos.spot = { kg: tot(satD.filter(s => s.SatisTipi === 'Spot'), s => s.kg), tl: tot(satD.filter(s => s.SatisTipi === 'Spot'), s => s.tutar) };
    pos.sat = { kg: tot(satD, s => s.kg), tl: tot(satD, s => s.tutar), smm: tot(satD, s => s.smm) };
    pos.sat.bk = pos.sat.tl - pos.sat.smm; pos.sat.marj = div(pos.sat.bk, pos.sat.tl);
    const pr = urunRows;
    pos.stok = { kg: tot(pr, r => r.fizKg), tl: tot(pr, r => r.stokDeger) };
    pos.tahsis = { kg: tot(pr, r => r.tahsisKg), tl: tot(pr, r => r.tahsisKg * r.maliyet) };
    pos.serbest = { kg: tot(pr, r => r.serbestKg), tl: tot(pr, r => r.serbestDeger), satisTL: tot(pr, r => r.serbestSatisDeger) };
    pos.bloke = { kg: tot(pr, r => r.blokeKg), tl: tot(pr, r => r.blokeKg * r.maliyet) };
    pos.hammadde = { kg: tot(D.HammaddeStok || [], h => h.MiktarKg), tl: tot(D.HammaddeStok || [], h => num(h.MiktarKg) * num(h.BirimMaliyetTLkg)), veriYok: !(D.HammaddeStok || []).length };
    pos.yariMamul = { kg: null, tl: null, veriYok: true };
    pos.plan = { kg: tot(pr, r => r.planKg), tl: tot(pr, r => r.planKg * r.maliyet) };
    pos.acigi = { kg: tot(pr, r => r.acigiKg), tl: tot(pr, r => r.acigiKg * r.maliyet) };
    pos.acigiPlanSonrasi = { kg: tot(pr, r => r.planSonrasiAcigiKg) };
    pos.gecik = { kg: tot(bagF.filter(b => b.durum === 'Gecikmiş'), b => b.acikKg), tl: tot(bagF.filter(b => b.durum === 'Gecikmiş'), b => b.acikTutar), n: bagF.filter(b => b.durum === 'Gecikmiş').length };
    pos.onc = { kg: tot(satP, s => s.kg), tl: tot(satP, s => s.tutar) };
    pos.oran = div(pos.bagGer.kg, pos.bag.kg);
    pos.topSip = { kg: pos.bag.kg + pos.spot.kg, tl: pos.bag.tl + pos.spot.tl }; pos.topSevk = { kg: pos.bagGer.kg + pos.spot.kg, tl: pos.bagGer.tl + pos.spot.tl }; pos.topOran = div(pos.topSevk.kg, pos.topSip.kg);
    pos.fat = { d: 0, p: 0 }; Object.keys(fatBy).forEach(c => { if (musOK(c) && M[c]) { pos.fat.d += fatBy[c].d; pos.fat.p += fatBy[c].p; } });
    pos.alacak = { bakiye: tot(musRows, r => r.bakiye), avans: tot(musRows, r => r.avans), vadeGecen: tot(musRows, r => r.vadeGecen) };

    // ---- aylık trendler
    const trend = {};
    satAll.filter(s => urunOK(s.UrunKodu) && musOK(s.MusteriKodu) && (!F.satisTipi || F.satisTipi === 'Tümü' || s.SatisTipi === F.satisTipi)).forEach(s => {
      const t = trend[s.ay] = trend[s.ay] || { ay: s.ay, bagKg: 0, bagTL: 0, spotKg: 0, spotTL: 0 };
      if (s.SatisTipi === 'Bağlantılı') { t.bagKg += s.kg; t.bagTL += s.tutar; } else { t.spotKg += s.kg; t.spotTL += s.tutar; } });
    const fatTrend = {}; (D.CariAylik || []).filter(r => musOK(r.MusteriKodu)).forEach(r => { const t = fatTrend[r.Donem] = fatTrend[r.Donem] || { ay: r.Donem, bag: 0, spot: 0 };
      if (r.Tip === 'Bağlantılı') t.bag += num(r.FaturaKDVDahil); else t.spot += num(r.FaturaKDVDahil); });

    // ---- projeksiyon (senaryo)
    const proj = projection(D, U, R, stok, planAll, bagF, urunRows, months, SC, dMonths, custFilter);

    // ---- fiyat analizi (ürün × müşteri × tip)
    const fiyat = []; const g1 = groupBy(satD, s => s.UrunKodu + '|' + s.MusteriKodu + '|' + s.SatisTipi);
    Object.keys(g1).forEach(k => { const a = g1[k]; const [uc, mc, tp] = k.split('|'); const kgs = sum(a, s => s.kg), tl = sum(a, s => s.tutar), sm = sum(a, s => s.smm);
      fiyat.push({ UrunKodu: uc, UrunAdi: (U[uc] || {}).UrunAdi, MusteriKodu: mc, MusteriUnvani: (M[mc] || {}).MusteriUnvani, SatisTipi: tp, kg: kgs, tl: tl, fiyat: div(tl, kgs), marj: div(tl - sm, tl), vade: num((M[mc] || {}).StandartVadeGun),
        refFiyat: (U[uc] || {}).refFiyat }); });

    const out = { P, SC, F: { dStart, dEnd, pStart, pEnd }, U, M, pos, urunRows, urunAktif, musRows, bagAll, bagF, satD, satP, planF, planAll, stok, trend: Object.values(trend).sort((a, b) => a.ay < b.ay ? -1 : 1),
      fatTrend: Object.values(fatTrend).sort((a, b) => a.ay < b.ay ? -1 : 1), proj, fiyat, months };
    out.kontroller = checks(D, out, toKg); out.kurallar = rules(D, out);
    return out;
  }

  function monthsBetween(a, b) { const [y1, m1] = a.split('-').map(Number), [y2, m2] = b.split('-').map(Number); return (y2 - y1) * 12 + (m2 - m1) + 1; }

  function projection(D, U, R, stok, planAll, bagF, urunRows, months, SC, dMonths, custFilter) {
    // Ürün × ay: Baş + Üretim×gerçekleşme − Bağlantı teslimi − Spot (spot, mevcut stokla sınırlı) = Son
    const rows = []; const byM = {};
    months.forEach((m, i) => byM[m] = { ay: m, sira: i + 1, basKg: 0, uretimKg: 0, bagKg: 0, bagTL: 0, spotTalepKg: 0, spotKg: 0, spotTL: 0, sonKg: 0, stokKg: 0, eksikKg: 0, ciro: 0, smm: 0, bk: 0, meyveKg: 0, sekerKg: 0 });
    const bset = new Set(bagF.map(b => b.BaglantiSatirID));
    const upBy = groupBy(D.UretimPlani || [], p => p.UrunKodu + '|' + p.PlanDonem);
    const tpBy = groupBy(planAll.filter(t => bset.has(t.BaglantiSatirID)), t => t.UrunKodu + '|' + t.PlanDonem);
    urunRows.forEach(r => { const c = r.UrunKodu; const u = U[c]; const rc = R[c] || {};
      let s = (stok[c] || {}).uygun || 0; const ver = (num(rc.Verim) || 1) * (num(SC.VerimCarpani) || 1);
      const cst = num(u.maliyet) * (1 + num(SC.MaliyetDegisim)); const sp = num(u.refFiyat) * (1 + num(SC.SpotFiyatDegisim));
      months.forEach(m => {
        const pk = sum(upBy[c + '|' + m] || [], p => p.PlanKg) * num(SC.UretimGerceklesme);
        const bl = tpBy[c + '|' + m] || []; const bk = sum(bl, t => t.kg), btl = sum(bl, t => t.tutar);
        const st = custFilter ? 0 : r.aylikSpotKg * num(SC.SpotHacimCarpani);
        const sk = Math.min(st, Math.max(0, s + pk - bk));
        const bas = s; s = s + pk - bk - sk;
        const o = byM[m]; o.basKg += bas; o.uretimKg += pk; o.bagKg += bk; o.bagTL += btl; o.spotTalepKg += st; o.spotKg += sk; o.spotTL += sk * sp;
        o.sonKg += s; o.stokKg += Math.max(0, s); o.eksikKg += Math.max(0, -s); o.ciro += btl + sk * sp; o.smm += (bk + sk) * cst;
        o.meyveKg += pk * num(rc.MeyveKgPerKg) / ver; o.sekerKg += pk * num(rc.SekerKgPerKg);
        if (bas || pk || bk || sk) rows.push({ UrunKodu: c, ay: m, basKg: bas, uretimKg: pk, bagKg: bk, spotKg: sk, sonKg: s, ciro: btl + sk * sp, smm: (bk + sk) * cst });
      }); });
    const ay = months.map(m => { const o = byM[m]; o.bk = o.ciro - o.smm; o.marj = div(o.bk, o.ciro); return o; });
    const T = k => sum(ay, a => a[k]);
    return { ay, rows, toplam: { ciro: T('ciro'), smm: T('smm'), bk: T('bk'), uretimKg: T('uretimKg'), bagKg: T('bagKg'), spotKg: T('spotKg'), meyveKg: T('meyveKg'), sekerKg: T('sekerKg'),
      sonStokKg: ay.length ? ay[ay.length - 1].stokKg : 0, sonEksikKg: ay.length ? ay[ay.length - 1].eksikKg : 0 } };
  }

  function checks(D, o, toKg) {
    const C = []; const add = (k, s, r, a) => C.push({ Kontrol: k, Seviye: s, Kayit: r, Aciklama: a });
    const U = o.U, M = o.M; const P = o.P;
    (D.Satislar || []).forEach(s => { if (!U[s.UrunKodu]) add('Eksik ürün kodu', 'Hata', s.SatirID, 'Satış satırındaki ürün ana veride yok: ' + s.UrunKodu);
      if (!M[s.MusteriKodu]) add('Eksik müşteri kodu', 'Hata', s.SatirID, 'Müşteri ana veride yok: ' + s.MusteriKodu);
      const nq = (s.SevkMiktari !== null && s.SevkMiktari !== undefined && s.SevkMiktari !== '') ? num(s.SevkMiktari) - num(s.IadeMiktari) : num(s.NetMiktar); if ((num(s.NetTutar) <= 0 || nq <= 0) && (s.Kaynak || '').indexOf('iade') < 0) add('Geçersiz fiyat/miktar', 'Hata', s.SatirID, 'Sıfır veya negatif fiyat/miktar');
      if (s.BaglantiSatirID && !o.bagAll.find(b => b.BaglantiSatirID === s.BaglantiSatirID)) add('Geçersiz bağlantı referansı', 'Hata', s.SatirID, s.BaglantiSatirID); });
    const seen = {}; (D.Satislar || []).forEach(s => { const k = s.SevkiyatNo + '|' + s.UrunKodu + '|' + s.NetMiktar + '|' + s.NetTutar + '|' + s.MusteriKodu; if (seen[k]) add('Mükerrer kayıt', 'Uyarı', s.SatirID, 'Aynı irsaliye/ürün/miktar/tutar: ' + seen[k]); else seen[k] = s.SatirID; });
    o.bagAll.forEach(b => { if (!U[b.UrunKodu]) add('Eksik ürün kodu', 'Hata', b.BaglantiSatirID, b.UrunKodu);
      if (!M[b.MusteriKodu]) add('Eksik müşteri kodu', 'Hata', b.BaglantiSatirID, b.MusteriKodu);
      if (b.fazla > 0) add('Bağlantı miktarını aşan teslimat', 'Uyarı', b.BaglantiSatirID, 'Fazla teslim: ' + b.fazla.toFixed(0) + ' ' + b.Birim);
      if (num(b.BirimFiyat) <= 0) add('Negatif/geçersiz fiyat', 'Hata', b.BaglantiSatirID, 'Birim fiyat ≤ 0');
      if (b.BitisTarihi && b.BaslangicTarihi && b.BitisTarihi < b.BaslangicTarihi) add('Uygunsuz tarih ilişkisi', 'Hata', b.BaglantiSatirID, 'Bitiş < başlangıç');
      if (!b.BitisTarihi) add('Eksik teslimat tarihi', 'Uyarı', b.BaglantiSatirID, 'Bitiş tarihi yok');
      if (b.durum === 'Açık' && Math.abs(num(b.ListeKalan) - b.acik) > 0.01 && (b.Kaynak || '').indexOf('Açık') === 0) add('Bağlantı bakiye mutabakatı', 'Uyarı', b.BaglantiSatirID, 'Hesaplanan açık ' + b.acik.toFixed(0) + ' ≠ ERP listesi ' + num(b.ListeKalan).toFixed(0)); });
    (D.Satislar || []).forEach(s => { const b = o.bagAll.find(x => x.BaglantiSatirID === s.BaglantiSatirID); if (b && s.SevkTarihi < b.BaglantiTarihi) add('Uygunsuz tarih ilişkisi', 'Uyarı', s.SatirID, 'Sevk tarihi bağlantı tarihinden önce'); });
    Object.keys(o.stok).forEach(c => { const s = o.stok[c]; if (s.tahsis - s.uygun > 0.01) add('Fiziksel stoktan fazla tahsis', 'Hata', c, 'Tahsis ' + s.tahsis.toFixed(0) + ' > uygun stok ' + s.uygun.toFixed(0));
    });
    const vars = Object.keys(U).filter(c => U[c] && !U[c].maliyetGercek && ((o.stok[c] && o.stok[c].fiz > 0) || o.satD.some(s => s.UrunKodu === c)));
    if (false) add('Eksik maliyet bilgisi', 'Uyarı', vars.length + ' ürün', 'Gerçek maliyet girilmemiş; varsayımsal standart maliyet kullanılıyor (Fiyat ve Maliyetler › GercekMaliyetTLkg)');
    (D.Kurlar || []).forEach(k => { if (!(num(k.EURTRY) > 0)) add('Geçersiz döviz kuru', 'Hata', k.Tarih, 'Kur ≤ 0'); });
    (D.Satislar || []).forEach(s => { if (s.ParaBirimi && s.ParaBirimi !== 'TL' && !(num(s.Kur) > 0)) add('Geçersiz döviz kuru', 'Hata', s.SatirID, 'Dövizli satışta kur yok'); });
    (D.KontrolLog || []).filter(l => l.Kontrol !== 'Maliyet verisi').forEach(l => add(l.Kontrol, l.Seviye, l.Kayit, l.Aciklama));
    return C;
  }

  function rules(D, o) {
    const P = o.P, out = []; const f0 = v => (v || 0).toLocaleString('tr-TR', { maximumFractionDigits: 0 }); const pc = v => (v * 100).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + '%';
    const add = (durum, ilgili, dayanak, tur, onem, aksiyon, sorumlu, kural, etki) => out.push({ durum, ilgili, dayanak, tur, onem, aksiyon, sorumlu, kural, etki: Math.abs(etki || 0) });
    const vm = o.U && Object.values(o.U).some(u => !u.maliyetGercek) ? ' (maliyet varsayımsal)' : '';
    o.urunRows.forEach(r => {
      if (r.acigiKg > 0) add('Kalan sipariş, satışa uygun stoktan fazla – stok yetersiz.', r.UrunAdi, `Kalan sipariş ${f0(r.acikKg)} kg (${f0(r.acikKg / r.kgF)} ${r.birimAd}); uygun stok ${f0(r.fizKg - r.blokeKg)} kg; eksik ${f0(r.acigiKg)} kg (${f0(r.acigiKg / r.kgF)} ${r.birimAd})`, 'Risk', r.acigiKg > 5000 ? 'Yüksek' : 'Orta', 'Eksik miktar için üretim / tedarik planlayın; müşterilerle teslim takvimini teyit edin.', 'Planlama / Üretim / Satış', 'R1', r.acigiKg * r.fiyatRef);
      if (r.spotFiyat && r.bagFiyat) { const d = (r.spotFiyat - r.bagFiyat) / r.bagFiyat; if (Math.abs(d) >= P.SpotBaglantiFarkEsik) add(d > 0 ? 'Spot satış fiyatı bağlantı fiyatından belirgin şekilde yüksek.' : 'Spot satış fiyatı bağlantı fiyatının altında.', r.UrunAdi, `Spot ${r.spotFiyat.toFixed(2)} TL/kg; bağlantılı ${r.bagFiyat.toFixed(2)} TL/kg; fark ${pc(d)}`, d > 0 ? 'Fırsat' : 'Risk', Math.abs(d) > 0.25 ? 'Yüksek' : 'Orta', d > 0 ? 'Serbest stoğun spot satışa yönlendirilmesini ve yeni bağlantı fiyatlarının güncellenmesini değerlendirin.' : 'Spot fiyat politikasını gözden geçirin; bağlantı fiyatının altında satışın gerekçesini kontrol edin.', 'Satış', 'R2', Math.abs(r.spotFiyat - r.bagFiyat) * r.spotKg); }
      const serbestYasli = r.fizKg > 0 ? Math.min(r.serbestKg, r.yas['90+'] || 0) : 0;
      if (r.serbestKg > 0 && serbestYasli / r.serbestKg >= P.YasliStokOranEsik && serbestYasli > 500) add(`Serbest stoğun önemli bölümü ${P.YasliStokGun} günü aşmış.`, r.UrunAdi, `Serbest stok ${f0(r.serbestKg)} kg; bunun ${f0(serbestYasli)} kg'ı (${pc(serbestYasli / r.serbestKg)}) 90+ gün`, 'Risk', 'Orta', 'Yaşlı stok için spot satış/kampanya planlayın; raf ömrü ve kalite kontrolünü yapın.', 'Satış / Kalite', 'R3', serbestYasli * r.fiyatRef);
      if (r.serbestKg > 0 && r.stokAy !== null && r.stokAy > P.StokFazlasiAyEsik) add('Serbest stok, mevcut spot satış hızına göre fazla.', r.UrunAdi, `Serbest stok ${f0(r.serbestKg)} kg (${f0(r.serbestKg / r.kgF)} ${r.birimAd}) ≈ ${r.stokAy.toFixed(1)} aylık spot satış`, 'Fırsat', r.serbestKg * r.fiyatRef > 2e6 ? 'Yüksek' : 'Orta', 'Yeni bağlantı/spot satış fırsatları arayın; üretim planında bu ürünü azaltın.', 'Satış / Planlama', 'R5', r.serbestKg * r.fiyatRef);
      if (r.serbestKg > 1000 && !r.satKg && !r.acikKg) add('Satış ve sipariş hareketi olmayan stok.', r.UrunAdi, `Stok ${f0(r.serbestKg)} kg (${f0(r.serbestKg / r.kgF)} ${r.birimAd}); dönemde sevkiyat ve açık sipariş yok`, 'Risk', 'Orta', 'Satış kanalı belirleyin; ihracat veya sanayi müşterilerine teklif verin.', 'Satış', 'R6', r.serbestKg * (r.fiyatRef || 100));
    });
    o.bagF.forEach(b => {
      if (b.durum === 'Gecikmiş') add('Bağlantı varsayılan teslim süresini aşmış, açık bakiye bulunuyor.', (o.M[b.MusteriKodu] || {}).MusteriUnvani + ' – ' + (o.U[b.UrunKodu] || {}).UrunAdi, `${b.BaglantiSatirID}: tarih ${b.BaglantiTarihi}; açık ${f0(b.acikKg)} kg (${f0(b.acikTutar)} TL)`, 'Risk', b.acikTutar > 500000 ? 'Yüksek' : 'Orta', 'Müşteriyle bağlantının durumunu teyit edin; revize/iptal veya teslim takvimi belirleyin. ERP kaydını güncelleyin.', 'Satış', 'R8', b.acikTutar);
      const age = (new Date(P.RaporTarihi) - new Date(b.BaglantiTarihi)) / 864e5;
      if (b.durum === 'Açık' && age >= P.DusukGerceklesmeGun && b.oran !== null && b.oran < P.DusukGerceklesmeOran && b.acikKg > 2000) add('Bağlantı gerçekleşme oranı düşük.', (o.M[b.MusteriKodu] || {}).MusteriUnvani + ' – ' + (o.U[b.UrunKodu] || {}).UrunAdi, `${b.BaglantiSatirID}: ${Math.round(age)} gün; gerçekleşme ${pc(b.oran)}; açık ${f0(b.acikKg)} kg`, 'Risk', b.acikKg > 20000 ? 'Yüksek' : 'Orta', 'Müşteriden çekiş takvimi isteyin; tahsisli stoğun bağlanma süresini değerlendirin.', 'Satış', 'R9', b.acikTutar);
      if (b.acigiKg > 0 && b.durum !== 'Tamamlandı') { /* müşteri bazında R10 aşağıda */ }
    });
    // R10 müşteri bazlı üretim açığı
    o.musRows.filter(m => m.acigiKg > 3000).forEach(m => add('Müşterinin kalan siparişlerinin bir bölümü stokla karşılanamıyor.', m.MusteriUnvani, `Kalan sipariş ${f0(m.acikKg)} kg; stoktan ayrılabilen ${f0(m.tahsisKg)} kg; stok eksiği ${f0(m.acigiKg)} kg`, 'Risk', m.acigiKg > 20000 ? 'Yüksek' : 'Orta', 'Teslim takvimini üretim planıyla eşleştirin; öncelik sırasını belirleyin.', 'Satış / Planlama', 'R10', m.acigiKg * (m.acikKg ? m.acikTL / m.acikKg : 0)));
    // R11 müşteri fiyat sapması (aynı ürün bağlantı fiyatı)
    const byU = {}; o.bagF.filter(b => b.durum !== 'İptal').forEach(b => (byU[b.UrunKodu] = byU[b.UrunKodu] || []).push(b));
    Object.keys(byU).forEach(c => { const a = byU[c]; const avg = a.reduce((t, b) => t + b.tutar, 0) / (a.reduce((t, b) => t + b.netKg, 0) || 1);
      a.forEach(b => { const d = (b.fiyatKg - avg) / avg; if (d <= -P.MusteriFiyatSapmaEsik && b.acikKg > 0) add('Müşteri bağlantı fiyatı, aynı ürünün ortalama bağlantı fiyatının belirgin altında.', (o.M[b.MusteriKodu] || {}).MusteriUnvani + ' – ' + (o.U[c] || {}).UrunAdi, `${b.BaglantiSatirID}: ${b.fiyatKg.toFixed(2)} TL/kg; ürün ort. ${avg.toFixed(2)} TL/kg; fark ${pc(d)}; açık ${f0(b.acikKg)} kg`, 'Risk', Math.abs(d) > 0.2 ? 'Yüksek' : 'Orta', 'Fiyat farkının gerekçesini (vade, hacim, dönem) kontrol edin; yeni bağlantılarda fiyat tabanı belirleyin.', 'Satış', 'R11', (avg - b.fiyatKg) * b.acikKg); }); });
    // R14 veri kalitesi: ERP'de kapanmamış bağlantı
    o.bagAll.filter(b => (b.Kaynak || '').indexOf('Açık') === 0 && Math.abs(num(b.ListeKalan) - b.acik) > 0.01).forEach(b => add('ERP bağlantı bakiyesi sevkiyatlarla uyuşmuyor (irsaliye siparişe bağlanmamış olabilir).', (o.M[b.MusteriKodu] || {}).MusteriUnvani + ' – ' + (o.U[b.UrunKodu] || {}).UrunAdi, `${b.BaglantiSatirID}: ERP kalan ${f0(b.ListeKalan)} ${b.Birim}; sevkiyatlara göre açık ${f0(b.acik)} ${b.Birim}`, 'Risk', 'Orta', 'ERP’de irsaliyeyi ilgili sipariş satırına bağlayın veya bağlantıyı kapatın; açık bağlantı raporu yanlış yükümlülük gösteriyor.', 'Satış Destek / Bilgi İşlem', 'R14', Math.abs(num(b.ListeKalan) - b.acik) * num(b.BirimFiyat)));
    const ord = { 'Yüksek': 0, 'Orta': 1, 'Düşük': 2 }; out.sort((a, b) => ord[a.onem] - ord[b.onem] || (a.tur === b.tur ? 0 : a.tur === 'Risk' ? -1 : 1) || b.etki - a.etki);
    return out;
  }

  const api = { compute, params, scenario };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.FurisanEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
