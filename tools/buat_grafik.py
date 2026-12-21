import json,csv,sys,numpy as np
from collections import Counter
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H=sys.argv[1]; OUT=sys.argv[2]
nama=["etanol","etilena","amonia","asetaldehida","aseton","toluena"]
m=json.load(open(H+"metrik_baseline.json")); q=json.load(open(H+"kuantisasi.json"))
rows=list(csv.DictReader(open(H+"skor_per_lipatan.csv")))
inner=list(csv.DictReader(open(H+"skor_dalam_baseline.csv")))
wkt=[int(r["us"]) for r in csv.DictReader(open(H+"waktu_inferensi.csv"))]
tel=[]
raw=open(H+"uji_telemetri_m5.txt","rb").read()
txt=raw.decode("utf-16") if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else raw.decode("utf-8","replace")
for l in txt.splitlines():
    t,_,b=l.partition(" ")
    if t.endswith("telemetry/inference"): tel.append(json.loads(b))
B="#2b6cb0";O="#dd6b20";G="#2f855a";R="#c53030";Gr="#718096"
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.25})
fig=plt.figure(figsize=(15,15),constrained_layout=True);gs=fig.add_gridspec(4,3)
fig.suptitle("Kelompok 11 (5A), D2: klasifikasi 6 gas tahan drift. Ringkasan hasil olah data",fontsize=15,fontweight="bold")
x=np.arange(3);w=.38
ax=fig.add_subplot(gs[0,0])
b=[f"B{r['batch_uji']}\n({r['jarak_batch']} batch)" for r in rows]
f1=[float(r["macro_f1"]) for r in rows];ba=[float(r["balanced_acc"]) for r in rows]
ax.bar(x-w/2,f1,w,color=B,label="macro-F1");ax.bar(x+w/2,ba,w,color=O,label="balanced acc")
for i,(a,c) in enumerate(zip(f1,ba)):
    ax.text(i-w/2,a+.01,f"{a:.2f}",ha="center",fontsize=9);ax.text(i+w/2,c+.01,f"{c:.2f}",ha="center",fontsize=9)
ax.set_xticks(x);ax.set_xticklabels(b);ax.set_ylim(0,1.3);ax.set_yticks([0,.2,.4,.6,.8,1.0]);ax.legend(frameon=False,loc="upper right",ncol=2)
ax.set_title("1. Skor uji maju per batch (garis dasar)")
ax=fig.add_subplot(gs[0,1]);n=[int(r["n"]) for r in rows]
ax.bar(["B8","B9","B10"],n,color=Gr);[ax.text(i,v+40,str(v),ha="center") for i,v in enumerate(n)]
ax.set_title("2. Jumlah sampel uji per batch");ax.set_ylabel("baris")
ax=fig.add_subplot(gs[0,2]);Cs=sorted({float(r["C"]) for r in inner})
mean=[np.mean([float(r["macro_f1"]) for r in inner if float(r["C"])==c]) for c in Cs]
ax.plot(range(4),mean,"o-",color=B);[ax.text(i,v+.003,f"{v:.3f}",ha="center") for i,v in enumerate(mean)]
ax.set_xticks(range(4));ax.set_xticklabels([str(c) for c in Cs]);ax.set_xlabel("C (grid, tidak diperlebar)");ax.set_ylabel("rerata macro-F1 dalam")
ax.set_ylim(.69,.76);ax.set_title("3. Pemilihan C pada validasi dalam\n(terbaik C=10, di tepi grid)")
for k,bt in enumerate(["batch8","batch9","batch10"]):
    ax=fig.add_subplot(gs[1,k]);cm=np.array(m["uji"][bt]["matriks_kerancuan"],float);cmn=cm/cm.sum(1,keepdims=True)
    ax.imshow(cmn,cmap="Blues",vmin=0,vmax=1);ax.grid(False)
    for i in range(6):
        for j in range(6): ax.text(j,i,int(cm[i,j]),ha="center",va="center",fontsize=8,color="white" if cmn[i,j]>.55 else "black")
    ax.set_xticks(range(6));ax.set_yticks(range(6));ax.set_xticklabels(range(1,7));ax.set_yticklabels(range(1,7))
    ax.set_xlabel("kelas prediksi");ax.set_ylabel("kelas sebenarnya");ax.set_title(f"{4+k}. Matriks kerancuan {bt.replace('batch','B')} (baris dinormalkan)")
ax=fig.add_subplot(gs[2,0]);ks=["batch8","batch9","batch10"]
f=[q["uji"][k]["f32_macro_f1"] for k in ks];i8=[q["uji"][k]["int8sim_macro_f1"] for k in ks]
ax.bar(x-w/2,f,w,color=B,label="float32");ax.bar(x+w/2,i8,w,color=G,label="int8 (simulasi)")
for i,(a,c) in enumerate(zip(f,i8)):
    ax.text(i-w/2,a+.01,f"{a:.3f}",ha="center",fontsize=8);ax.text(i+w/2,c+.01,f"{c:.3f}",ha="center",fontsize=8)
bl=[q["uji"][k]["beda_label_f32_vs_int8sim"] for k in ks]
ax.set_xticks(x);ax.set_xticklabels([f"B{8+i}\nbeda label: {bl[i]}" for i in range(3)])
ax.set_ylim(0,1.3);ax.set_yticks([0,.2,.4,.6,.8,1.0]);ax.legend(frameon=False,loc="upper right",ncol=2);ax.set_title("7. Kuantisasi int8 vs float32 (macro-F1)")
ax=fig.add_subplot(gs[2,1]);vals=[q["ukuran_bobot_byte"],q["penyangga_kerja_byte"]]
ax.barh(["bobot","penyangga kerja"],vals,color=[B,O]);ax.plot([4096,4096],[-.4,.4],color=R,lw=2);ax.plot([1024,1024],[.6,1.4],color=R,lw=2)
ax.text(4096,-.55,"anggaran 4096",color=R,ha="right",fontsize=9);ax.text(1024,1.55,"anggaran 1024",color=R,ha="left",fontsize=9)
for i,v in enumerate(vals): ax.text(v+60,i-.18,f"{v} B",va="center")
ax.set_xlim(0,4500);ax.set_ylim(-.9,1.9);ax.set_title("8. Pemakaian memori model (byte)")
ax=fig.add_subplot(gs[2,2]);ax.hist(wkt,bins=range(min(wkt),max(wkt)+3),color=B)
med=np.median(wkt);p95=np.percentile(wkt,95);top=ax.get_ylim()[1]
ax.axvline(med,color=R,ls="--");ax.text(med+1,top*.92,f"median {med:.0f} µs",color=R)
ax.axvline(p95,color=Gr,ls=":");ax.text(p95+1,top*.8,f"p95 {p95:.0f} µs",color=Gr)
ax.set_xlabel("µs");ax.set_ylabel("jumlah");ax.set_title("9. Waktu inferensi di papan (uji acuan, 1000 ulang)")
ax=fig.add_subplot(gs[3,0]);lt=[d["latensi_inferensi_us"] for d in tel];ax.plot(range(1,len(lt)+1),lt,"o-",color=O)
ax.set_ylim(0,max(lt)*1.4);ax.set_xlabel("pesan ke-");ax.set_ylabel("µs");ax.set_title("10. Latensi inferensi saat telemetri berjalan\n(WiFi+MQTT aktif, broker lokal)")
ax=fig.add_subplot(gs[3,1]);c=Counter(d["label"] for d in tel);ks2=[k for k in nama if k in c]
ax.bar(range(len(ks2)),[c[k] for k in ks2],color=G);ax.set_xticks(range(len(ks2)));ax.set_xticklabels(ks2,rotation=25,ha="right");ax.set_ylabel("pesan")
ax.set_title(f"11. Label prediksi pada {len(tel)} pesan telemetri\n(replay vektor acuan D2)")
ax=fig.add_subplot(gs[3,2]);mx=[max(d["skor"]) for d in tel];ax.bar(range(1,len(mx)+1),mx,color=B)
ax.set_ylim(0,1.05);ax.set_xlabel("pesan ke-");ax.set_ylabel("skor tertinggi");ax.set_title("12. Keyakinan model per pesan (skor maks)")
fig.text(0.5,-0.012,"Catatan: urutan nama kelas masih [PERLU VERIFIKASI] terhadap kartu data D2. Hasil baseline: satu kali jalan, bukan kurva peluruhan halus.",ha="center",fontsize=9,color=Gr)
fig.savefig(OUT,dpi=130,bbox_inches="tight");print("ok",len(tel))
