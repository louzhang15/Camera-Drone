import csv, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
R=1.4432
rows=[
("Rotor Village","Power","BetaFPV Lava II 1S 480 mAh HV 95C LiHV, BT2.0 (4 pack)",1,32.99,"CAD","Checked live 21 Dec: 36 in stock, ships today","about 24 Dec by UPS","https://rotorvillage.ca/betafpv-lava-ii-1s-480mah-hv-95c-lihv-battery-bt2-0-4pc/","61 x 15.5 x 6 mm, 12.6 g. The cradle was widened to fit it. Charge to 4.2 V on your Adafruit charger."),
("Rotor Village","Power","BetaFPV BT2.0 power connectors (5 pairs)",1,11.99,"CAD","Checked live 21 Dec: 6 in stock, ships today","about 24 Dec by UPS","https://rotorvillage.ca/betafpv-bt2-0-power-connector-5-pairs/","One male on the drone power lead, one female on the charge lead, 3 spare pairs. Rated 9 A."),
("Rotor Village","Shipping","Rotor Village shipping, UPS",1,12.00,"CAD","Estimate, real rate shown at checkout","","https://rotorvillage.ca/shipping-returns/","Pick UPS and order before 11 AM Montreal time to ship the same day from Winkler MB."),
("DigiKey","Flight","Seeed XIAO ESP32S3, plain or pre-soldered (DigiKey 102010634)",1,13.56,"CAD","DigiKey page: 292 in stock","1 to 2 days","https://www.digikey.ca/en/products/detail/seeed-technology-co-ltd/102010634/26553885","Flight computer. Runs the prebuilt ESP-FLY ESP-Drone binary, no code changes."),
("DigiKey","Camera","Adafruit MiniBoost 5 V 1 A, TPS61023 (Adafruit 4654)",1,6.34,"CAD","DigiKey page: 2,474 in stock","1 to 2 days","https://digikey.ca/en/products/detail/adafruit-industries-llc/4654/12697636","Replaces the MT3608. Fixed 5.2 V, so no trimmer to set. 17.8 x 11.3 mm, 1 g."),
("DigiKey","Flight","AO3400A N MOSFET, SOT-23",5,0.60,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/result?keywords=AO3400A","4 motor switches plus 1 spare."),
("DigiKey","Flight","1N5819 Schottky diode",5,0.50,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/result?keywords=1N5819","Motor flyback diodes, 1 spare."),
("DigiKey","Wiring","Resistors 1/4 W: 100 ohm x4, 10k x4, 100k 1 % x2",1,1.50,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/filter/through-hole-resistors/53","Gate resistors, gate pulldowns, battery sense divider."),
("DigiKey","Wiring","Capacitors: 220 uF 6.3 V low-ESR x2, 10 uF ceramic x2, 100 nF x1",1,2.50,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/filter/aluminum-electrolytic-capacitors/58","Battery line, camera 5 V line, battery sense filter."),
("DigiKey","Wiring","2.54 mm female header, 7 pin",2,1.20,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/result?keywords=female%20header%207%20position%202.54","The XIAO plugs into these, so it can be swapped."),
("DigiKey","Wiring","Perfboard, at least 40 x 24 mm",1,5.00,"CAD","Estimate","1 to 2 days","https://www.digikey.ca/en/products/result?keywords=perfboard","Driver board."),
("DigiKey","Shipping","DigiKey shipping (orders under C$100)",1,15.00,"CAD","DigiKey policy","","https://www.digikey.ca/en/help-support/delivery-information/delivery-time-and-cost","Duties included. Most orders arrive in 1 to 2 days."),
("Amazon.ca","Camera","ESP32-CAM (OV2640) with ESP32-CAM-MB USB board",1,20.00,"CAD","Estimate, check the Prime date before buying","1 to 3 days with Prime","https://www.amazon.ca/ESP32-CAM-MB-Development-OV2640-Camera-4-75V-5-25V/dp/B0FB57GXHF","Any AI-Thinker ESP32-CAM with the MB board fits. A 2 pack (about C$28) gives a spare."),
("Amazon.ca","Flight","8520 coreless brushed motors, 2 CW + 2 CCW (4 pack)",1,15.00,"CAD","Estimate, check the Prime date before buying","1 to 3 days with Prime","https://www.amazon.ca/powerday-Coreless-53000rpm-8-5x20mm-Propeller/dp/B078GGKQDY","One set. Do not use the 75 mm props in the box: they hit the guards."),
("Amazon.ca","Flight","65 mm props for 8520 motors, CW + CCW (4 pairs)",1,10.00,"CAD","Estimate, check the Prime date before buying","1 to 3 days with Prime","https://www.amazon.ca/XYWHPGV-Propellers-Coreless-Quadcopter-Miniquads/dp/B0CQLS3PVS","Prop hole must match the motor shaft (0.8 or 1.0 mm). Check both listings say the same."),
("Amazon.ca","Flight","MPU6050 GY-521 board (3 pack)",1,12.00,"CAD","Estimate, check the Prime date before buying","1 to 3 days with Prime","https://www.amazon.ca/s?k=gy-521+mpu6050","The gyro ESP-Drone expects. 2 spares."),
("Amazon.ca","Wiring","JST-PH 2.0 kit with pre-crimped leads (2 and 5 pin)",1,16.00,"CAD","Estimate, check the Prime date before buying","1 to 3 days with Prime","https://www.amazon.ca/s?k=jst+ph+2.0+connector+kit+pre-crimped","Motors, gyro, boost and camera all plug in."),
("Amazon.ca","Frame","M2 x 6 mm self-tapping screws (optional, skip if you have some)",1,10.00,"CAD","Optional estimate","1 to 3 days with Prime","https://www.amazon.ca/s?k=m2+self+tapping+screws","4 hold the battery cradle, 2 hold the driver board."),
("Amazon.ca","Frame","Thin double-sided foam tape (optional, skip if you have some)",1,8.00,"CAD","Optional estimate","1 to 3 days with Prime","https://www.amazon.ca/s?k=double+sided+foam+tape+thin","Gyro, boost and a 1.5 mm strip on top of the battery."),
("Owned","Power","Adafruit 4410 USB-C LiPo charger (from the robot)",1,0.00,"CAD","Owned","now","","Charges one pack at a time through a BT2.0 female to JST-PH lead. Close its 500 mA jumper. Check polarity with a meter first."),
("Owned","Frame","PETG prints: frame, cradle, cover, 4 guards, fit coupon",1,0.00,"CAD","Your filament","now","","About 50 g of PETG. A 25 mm filament offcut is the battery pin; 4 straightened paperclips stiffen the cradle legs."),
]
out=[list(r)+[round(r[4],2), round(r[4]*r[3],2)] for r in rows]
total=sum(o[11] for o in out); core=sum(o[11] for o in out if 'optional' not in o[6].lower())
with open("Order-list.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["Store","Section","Item","Qty","Unit price","Currency","Status","Arrives","Link","Note","Unit C$","Line C$"]); w.writerows(out)
wb=openpyxl.Workbook(); ws=wb.active; ws.title="EMBER Mini"
ws.append(["Store","Section","Item","Qty","Unit C$","Line C$","Status","Arrives","Link","Note"])
for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="333333")
for o in out:
    ws.append([o[0],o[1],o[2],o[3],o[10],None,o[6],o[7],o[8],o[9]]); i=ws.max_row; ws[f"F{i}"]=f"=D{i}*E{i}"
    if o[8]: ws[f"I{i}"].hyperlink=o[8]; ws[f"I{i}"].style="Hyperlink"
    st=o[6].lower(); col="E2EFDA" if "optional" in st else ("FFF2CC" if "estimate" in st else None)
    if col:
        for c in ws[i]: c.fill=PatternFill("solid",fgColor=col)
last=ws.max_row; ws.append([])
ws.append(["","","Core total with shipping, before tax","","",f'=SUMIFS(F2:F{last},G2:G{last},"<>Optional*")'])
ws.append(["","","Total with the optional screws and tape","","",f"=SUM(F2:F{last})"])
ws.append(["","","Fast list, 21 Dec 2026. Everything arrives in Montreal by about 24 to 29 Dec. Yellow = estimate (Amazon.ca and DigiKey block automatic checks), green = optional."])
for col,wd in zip("ABCDEFGHIJ",[13,9,58,5,10,10,34,20,40,70]): ws.column_dimensions[col].width=wd
for row in ws.iter_rows(min_row=2):
    for c in row[4:6]: c.number_format='"C$"#,##0.00'
    row[9].alignment=Alignment(wrap_text=True)
wb.save("EMBER-Mini-order-list.xlsx"); print(total, core)
