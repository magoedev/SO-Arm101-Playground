# Notebook: Dell Pro 14 Premium (PA14250)

Steuert die Arme, nimmt Datensätze auf und führt Policies aus. Werte am 16.12.2026 am Gerät ausgelesen, sofern nicht anders angegeben.

| | |
|---|---|
| CPU | Intel Core Ultra 7 268V (Lunar Lake), 8 Kerne, bis 5,0 GHz |
| RAM | 32 GB, fest verbaut, **nicht erweiterbar**, GPU teilt ihn mit |
| GPU | Intel Arc 140V, integriert; 8 Xe-Kerne (Notebookcheck) |
| NPU | Intel, 48 TOPS bei INT8 (Hersteller) |
| SSD | 512 GB, davon ca. 285 GB frei |
| Anschlüsse | 2× Thunderbolt 4 (USB-C), weitere USB-Ports, HDMI |
| Funk | Intel BE201 (Wi-Fi 7) |
| System | Ubuntu 26.04.1 LTS |

## Eignung

| Aufgabe | Bewertung |
|---|---|
| Teleoperation und Aufnahme, 2 Kameras @ 30 fps | gut |
| ACT-Inferenz auf der CPU | nutzbar: 250–300 ms pro Durchlauf, vereinzelt bis 880 ms. `n_action_steps` bei 20–30 halten |
| Temporal Ensembling | geht nicht, bräuchte einen Durchlauf alle 33 ms |
| VLA-Modelle (SmolVLA und größer) | lokal voraussichtlich zu langsam, nicht gemessen |
| Training | Cloud |
| CAD-Skripte und Slicen | leistungsmäßig ausreichend; OpenSCAD, FreeCAD und Slicer wurden nicht gefunden |

**Ungenutzte Reserve:** GPU und NPU. Das installierte PyTorch (`2.15.0+cu132`) ist die CUDA-Version und meldet weder CUDA noch Intel-GPU (`xpu`) als verfügbar. Ein Test mit passendem PyTorch oder OpenVINO könnte die Inferenz beschleunigen. Ob und wie stark, ist offen.

## Besonderheiten

- **Python 3.12 für LeRobot und LeLab.** Das System-`python3` ist 3.14, damit stürzt LeRobot ab ([Learnings](../setup/LEARNINGS.md#2-python-314-lerobot-train-und-lerobot-rollout-stürzen-sofort-ab)).
- **Eingebaute Kamera** läuft über den Intel-Bildprozessor (IPU7) und belegt `/dev/video0` bis `31`. USB-Kameras beginnen deshalb bei 32 ([Patch](../setup/README.md#kamera-patch-für-lelab)).

## Quellen

- [Intel: Core Ultra 7 268V](https://www.intel.com/content/www/us/en/products/sku/240958/intel-core-ultra-7-processor-268v-12m-cache-up-to-5-00-ghz/specifications.html)
- [Notebookcheck: Core Ultra 7 268V](https://www.notebookcheck.net/Intel-Core-Ultra-7-268V-Processor-Benchmarks-and-Specs.883668.0.html)
- Laufzeiten der Inferenz: [Learnings Mützen-Sortierer](../projects/01-gnomehat-sorter/LEARNINGS.md)
