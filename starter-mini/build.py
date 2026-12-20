import csv, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
R=1.4432
rows=[
("Flight","Seeed XIAO ESP32S3 (flight computer, no camera)",1,16.95,"CAD","Listed, stock not shown","https://www.universal-solder.ca/product/seeed-studio-xiao-esp32s3/","Runs the open-source ESP-Drone firmware, the same code as Seeed's ESP-FLY kit."),
("Flight","MPU6050 gyro/accelerometer board (GY-521)",1,6.00,"CAD","Estimate","https://docs.espressif.com/projects/espressif-esp-drone/en/latest/hardware.html","The sensor ESP-Drone expects. Any GY-521 from Amazon.ca or a local shop."),
("Flight","8520 coreless brushed motors, 2 CW + 2 CCW, with 65 mm props",2,10.00,"USD","Estimate (motors alone US$3.99, in stock)","https://speedyfpv.com/products/usaq-8520-coreless-brushed-motor-set-53-000rpm-with-2cw-2ccw-65mm-propellers-1","Two sets, because brushed motors wear out. 5 g each."),
("Flight","Motor driver parts: 4 AO3400 MOSFETs, 4 Schottky diodes, 4 resistors, perfboard, 26 AWG wire",1,10.00,"CAD","Estimate","https://www.digikey.ca/","One small hand-soldered board. Same circuit as ESP-FLY."),
("Camera","ESP32-CAM (OV2640) with ESP32-CAM-MB USB programmer",1,15.78,"USD","In stock (5 left), ships after 28 Dec","https://www.universal-solder.ca/product/esp32-cam-with-esp32-cam-mb-usb-programming-adapter/","Canadian seller in Windsor ON. The USB programmer stays on the desk. About 10 g on the drone."),
("Camera","5 V boost module (MT3608, 2 pack)",1,4.00,"CAD","Estimate","https://universal-solder.ca/","Turns the 1S pack into 5 V for the ESP32-CAM. Set it to 5.0 V with a multimeter BEFORE connecting the camera; they often ship set to 12 V or more."),
("Power","BetaFPV 450 mAh HV 1S 30C LiPo, BT2.0 (4 pack)",1,25.00,"CAD","Estimate (price not shown)","https://rotorvillage.ca/betafpv-450mah-hv-1s-30c-lipo-bt2-0-4pk/","12.7 g, 61 x 15 x 7.5 mm. BT2.0 plug is rated 9 A; the drone pulls about 6 A hovering, 10 A peak. PH2.0 packs are rated about 2 A, too low."),
("Power","BT2.0 1S pigtails, 22 AWG (6 pack)",1,5.99,"USD","Listed as available","https://betafpv.com/products/bt2-0-1s-whoop-cable-pigtail","One feeds the drone board. Spares for repairs."),
("Wiring","JST-PH 2.0 connector kit with crimped leads (2 and 5 pin)",1,12.00,"CAD","Estimate","https://www.amazon.ca/s?k=jst+ph+2.0+connector+kit+pre-crimped","Every motor, the gyro and the camera plug in, so a broken part unplugs instead of being cut out."),
("Wiring","2.54 mm female headers, 7 pin (pack)",1,3.00,"CAD","Estimate","https://universal-solder.ca/","The XIAO plugs into these on the driver board, so it can be swapped."),
("Wiring","Capacitors: 220 uF 6.3 V low-ESR x2, 10 uF ceramic x2",1,3.00,"CAD","Estimate","https://www.digikey.ca/","Smooths motor noise on the battery line and the camera 5 V line."),
("Power","BetaFPV BT2.0 USB charger and voltage tester V2 (2 ports, 1 A)",1,6.99,"USD","Listed as available","https://betafpv.com/collections/bt2-0-battery-related/products/bt2-0-battery-charger-and-voltage-tester-v2","Needed: the XIAO charges at only 50 mA. Also shows pack voltage."),
("Wiring","Battery sense: 2 x 100k 1 % resistors and 1 x 100 nF capacitor",1,1.00,"CAD","Estimate","https://www.digikey.ca/","Lets the flight board read battery voltage on D1."),
("Frame","Double-sided foam tape (thin)",1,4.00,"CAD","Estimate","https://www.amazon.ca/s?k=double+sided+foam+tape+thin","Mounts the gyro and boost; foam damps vibration."),
("Frame","M2 x 6 mm self-tapping screws (pack)",1,6.00,"CAD","Estimate","https://www.amazon.ca/s?k=m2+self+tapping+screws","4 hold the battery cradle, 2 hold the driver board."),
("Frame","PETG printed frame, battery cradle, cover, 4 prop guards, fit coupon",1,0.00,"CAD","Your filament","","About 50 g of PETG on the A1 including the coupon. Filament offcuts make the pins: one 25 mm battery pin and two 6 mm cover pins. 4 straightened paperclips stiffen the cradle legs."),
]
out=[list(r)+[round(r[3]*(R if r[4]=='USD' else 1),2)] for r in rows]
for o in out: o.append(round(o[8]*o[2],2))
total=sum(o[9] for o in out); core=sum(o[9] for o in out if 'optional' not in o[5].lower())
with open("Order-list.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["Section","Item","Qty","Unit price","Currency","Status","Link","Note","Unit C$","Line C$"]); w.writerows(out)
wb=openpyxl.Workbook(); ws=wb.active; ws.title="EMBER Mini"
ws.append(["Section","Item","Qty","Unit C$","Line C$","Listed price","Status","Link","Note"])
for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="333333")
for o in out:
    ws.append([o[0],o[1],o[2],o[8],None,f"{o[3]:.2f} {o[4]}",o[5],o[6],o[7]]); i=ws.max_row; ws[f"E{i}"]=f"=C{i}*D{i}"
    if o[6]: ws[f"H{i}"].hyperlink=o[6]; ws[f"H{i}"].style="Hyperlink"
    st=o[5].lower(); col="F8CBAD" if "backorder" in st else ("FFF2CC" if "estimate" in st or "not shown" in st else None)
    if col:
        for c in ws[i]: c.fill=PatternFill("solid",fgColor=col)
last=ws.max_row; ws.append([])
ws.append(["","Total (before shipping and tax)","","",f"=SUM(E2:E{last})"])
ws.append(["","USD converted at 1.4432 CAD (18 Dec 2026). Checked 20 Dec 2026. Yellow = estimate, red = backorder."])
for col,wd in zip("ABCDEFGHI",[9,62,5,10,10,13,30,40,70]): ws.column_dimensions[col].width=wd
for row in ws.iter_rows(min_row=2):
    for c in row[3:5]: c.number_format='"C$"#,##0.00'
    row[8].alignment=Alignment(wrap_text=True)
wb.save("EMBER-Mini-order-list.xlsx"); print(total, core)
