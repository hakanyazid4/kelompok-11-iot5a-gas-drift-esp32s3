# Sumber data: dok/dat/skor_per_lipatan.dat (salinan hasil/skor_per_lipatan.csv)
# Jalankan dari akar proyek:  gnuplot dok/gnuplot/skor_per_lipatan.gp
set terminal pdfcairo size 12cm,7.5cm font "Helvetica,10"
set output "dok/gbr/skor_per_lipatan.pdf"
set datafile separator ","
set xlabel "Jarak batch dari batch latih terakhir (B7)"
set ylabel "Skor pada batch uji"
set xrange [0.5:3.5]
set xtics 1
set yrange [0:1.05]
set grid
set key bottom left
plot "dok/dat/skor_per_lipatan.dat" every ::1 using 2:6 with linespoints pt 7 lw 2 title "macro-F1", \
     "" every ::1 using 2:7 with linespoints pt 5 lw 2 title "akurasi seimbang"
