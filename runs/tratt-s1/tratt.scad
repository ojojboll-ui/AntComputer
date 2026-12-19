// Myrornas högtalartratt för iPhone 12. Mått i mm.
// Telefonens nederkant skjuts ner i hylsan; ljudet går från gallret genom kammaren ut i tratten.
$fn = 96;
vagg = 1.6;
hylsa_djup = 13.0;
galler_x = 17.0;   // avstånd från telefonens mittlinje till högtalargallrets mitt
kammare_h = 4;

module tratt_form() { rotate_extrude() polygon([[4.00, 0.00], [4.00, 6.50], [10.33, 13.00], [10.33, 19.50], [10.33, 26.00], [23.00, 32.50], [10.33, 39.00], [29.33, 45.50], [10.33, 52.00], [35.67, 58.50], [16.67, 65.00], [35.67, 71.50], [23.00, 78.00], [24.60, 78.00], [37.27, 71.50], [18.27, 65.00], [37.27, 58.50], [11.93, 52.00], [30.93, 45.50], [11.93, 39.00], [24.60, 32.50], [11.93, 26.00], [11.93, 19.50], [11.93, 13.00], [5.60, 6.50], [5.60, 0.00]]); }

difference() {
  union() {
    // hylsa runt telefonens nederkant (golv på 2 mm under telefonen)
    translate([-36.15-vagg, -4.1000000000000005-vagg, 0]) cube([72.3+2*vagg, 8.200000000000001+2*vagg, hylsa_djup + 2]);
    // kammare under golvet som samlar ljudet från gallret
    translate([galler_x - 8.0-vagg, -2.0-vagg, -kammare_h]) cube([16.0+2*vagg, 4.0+2*vagg, kammare_h + 0.01]);
    // tratten, pekar nedåt bort från telefonen
    translate([galler_x, 0, -kammare_h]) mirror([0,0,1]) tratt_form();
  }
  // plats för telefonen
  translate([-36.15, -4.1000000000000005, 2]) cube([72.3, 8.200000000000001, hylsa_djup + 1]);
  // öppning i golvet mot gallret och kammarens hålrum
  translate([galler_x - 8.0, -2.0, -kammare_h + 0.01]) cube([16.0, 4.0, kammare_h + 2.1]);
  // trattens insida
  translate([galler_x, 0, -kammare_h]) mirror([0,0,1])
    rotate_extrude() polygon([[0.00, -0.10], [4.00, 0.00], [4.00, 6.50], [10.33, 13.00], [10.33, 19.50], [10.33, 26.00], [23.00, 32.50], [10.33, 39.00], [29.33, 45.50], [10.33, 52.00], [35.67, 58.50], [16.67, 65.00], [35.67, 71.50], [23.00, 78.00], [0.00, 78.10]]);
}
