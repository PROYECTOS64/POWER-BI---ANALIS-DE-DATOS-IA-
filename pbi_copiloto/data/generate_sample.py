"""
PBI-Copiloto — Generador de dataset sintético de ventas retail.
Incluye problemas de calidad de datos intencionales para pruebas.
Ejecución: python data/generate_sample.py
"""
import random
import datetime
import csv
import os
from pathlib import Path

random.seed(42)

# ── Directorio de salida ──────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
SAMPLE_DIR = SCRIPT_DIR / "sample"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

# ── Datos base ────────────────────────────────────────────────────────────────
NOMBRES = [
    "Carlos García", "María López", "Juan Martínez", "Ana Sánchez", "Pedro Rodríguez",
    "Laura González", "Miguel Fernández", "Isabel Díaz", "Antonio Moreno", "Carmen Jiménez",
    "Francisco Ruiz", "Elena Torres", "David Navarro", "Pilar Domínguez", "José Herrera",
    "Rosa Vargas", "Manuel Castillo", "Cristina Molina", "Alejandro Morales", "Lucía Ortega",
    "Roberto Delgado", "Patricia Castro", "Sergio Ramos", "Beatriz Vega", "Emilio Ríos",
    "Silvia Reyes", "Pablo Flores", "Nuria Medina", "Raúl Cruz", "Sandra Guerrero",
    "Javier Blanco", "Teresa Rojas", "Hugo Peña", "Marta León", "Víctor Romero",
    "Alicia Montoya", "Óscar Fuentes", "Rocío Aguilar", "Eduardo Pardo", "Gloria Santos",
    "Adrián Marín", "Verónica Prieto", "Fernando Cortés", "Lorena Ibáñez", "Diego Rubio",
    "Paula Giménez", "Alberto Serrano", "Natalia Mora", "Tomás Iglesias", "Irene Cabrera",
    "Gonzalo Muñoz", "Vanessa Soto", "Ricardo Álvarez", "Mónica Pascual", "Héctor Gallego",
    "Esther Miranda", "Marcos Núñez", "Susana Cano", "Enrique Santamaría", "Amparo Bravo",
    "Nicolás Arias", "Carolina Méndez", "Ramón Guerrero", "Rebeca Lozano", "Germán Peinado",
    "Miriam Esteve", "Álvaro Soler", "Concepción Vidal", "Ignacio Roca", "Encarna Pérez",
    "Borja Conde", "Yolanda Urbano", "Dionisio Palomo", "Josefina Campos", "Isidoro Lara",
    "Antonia Carrasco", "Ángel Salas", "Catalina Andreu", "Clemente Baena", "Florencia Nieto",
    "Abundio Crespo", "Hortensia Villar", "Leandro Estrada", "Remedios Fuertes", "Félix Hurtado",
    "Dolores Bermúdez", "Eugenio Expósito", "Virtudes Carrillo", "Secundino Benítez", "Piedad Colón",
    "Mauricio Aranda", "Margarita Ocaña", "Celso Tovar", "Assumpta Trujillo", "Maximiliano Fuente",
    "Concha Redondo", "Urbano Cuesta", "Emerita Ponce", "Primitivo Montes", "Macarena Roldán",
    "Laureano Cabello", "Serafina Huerta", "Teófilo Bravo", "Emperatriz Almendros"
]

CIUDADES_BASE = [
    "Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza",
    "Málaga", "Murcia", "Palma", "Bilbao", "Alicante",
    "Córdoba", "Valladolid", "Vigo", "Gijón", "Granada",
    "Hospitalet", "Vitoria", "Coruña", "Elche", "Oviedo"
]

CATEGORIAS_BASE = ["Electrónica", "Ropa", "Hogar", "Deportes", "Alimentación"]

PRODUCTOS_POR_CAT = {
    "Electrónica": [
        ("Smartphone Samsung A54", 499.99), ("Laptop HP Pavilion", 749.99),
        ("Auriculares Sony WH-1000XM5", 279.99), ("Tablet Lenovo Tab", 329.99),
        ("Smartwatch Xiaomi", 129.99), ("Cámara Canon EOS", 899.99),
        ("Monitor 27\" LG", 349.99), ("Teclado mecánico Logitech", 119.99),
        ("Ratón gaming Razer", 79.99), ("Altavoz JBL Bluetooth", 89.99),
    ],
    "Ropa": [
        ("Chaqueta de cuero negro", 189.99), ("Vestido floral verano", 59.99),
        ("Pantalones vaqueros slim", 69.99), ("Zapatillas deportivas Nike", 119.99),
        ("Camisa de lino blanca", 45.99), ("Jersey de lana Merino", 89.99),
        ("Abrigo de invierno", 229.99), ("Shorts de playa", 35.99),
        ("Calcetines pack x5", 14.99), ("Cinturón de cuero genuino", 39.99),
    ],
    "Hogar": [
        ("Aspiradora Dyson V11", 499.99), ("Cafetera Nespresso", 149.99),
        ("Set de sábanas 100% algodón", 79.99), ("Lámpara de pie moderna", 129.99),
        ("Robot de cocina Thermomix", 1199.99), ("Frigorífico Samsung", 799.99),
        ("Almohada viscoelástica", 89.99), ("Set de ollas Tefal", 159.99),
        ("Planta artificial decorativa", 49.99), ("Marco de fotos digital", 89.99),
    ],
    "Deportes": [
        ("Bicicleta de montaña Trek", 899.99), ("Pesa rusa 16 kg", 49.99),
        ("Mat de yoga premium", 39.99), ("Proteína whey 2kg", 69.99),
        ("Zapatillas de running Asics", 139.99), ("Banda elástica pack x3", 24.99),
        ("Cuerda de salto inteligente", 34.99), ("Raqueta de tenis Wilson", 189.99),
        ("Guantes de boxeo Everlast", 59.99), ("Casco de ciclismo Giro", 119.99),
    ],
    "Alimentación": [
        ("Aceite de oliva virgen extra 5L", 29.99), ("Café molido 1kg Premium", 19.99),
        ("Vino Rioja Reserva x6", 89.99), ("Pack mixto frutos secos", 34.99),
        ("Chocolate belga artesano", 14.99), ("Mermelada artesana pack x6", 22.99),
        ("Jamón ibérico de bellota 1kg", 149.99), ("Miel pura de flores 1kg", 18.99),
        ("Pasta italiana premium pack", 12.99), ("Té verde japonés Matcha 200g", 24.99),
    ],
}

METODOS_PAGO = ["Tarjeta", "Efectivo", "Transferencia"]

# ── Generar problemas de calidad de datos ─────────────────────────────────────
# Variaciones de capitalización para ciudades (intencional)
def ciudad_con_variacion(ciudad, idx):
    """Introduce variaciones de capitalización en ~15% de los registros."""
    if idx % 7 == 0:
        return ciudad.upper()          # "MADRID"
    elif idx % 11 == 0:
        return ciudad.lower()          # "madrid"
    return ciudad                      # "Madrid"

# Variaciones de formatos de fecha (intencional)
def fecha_con_variacion(fecha, idx):
    """Introduce 3 formatos de fecha distintos mezclados."""
    variant = idx % 3
    if variant == 0:
        return fecha.strftime("%d/%m/%Y")    # DD/MM/YYYY
    elif variant == 1:
        return fecha.strftime("%Y-%m-%d")    # YYYY-MM-DD (ISO)
    else:
        return fecha.strftime("%m-%d-%Y")    # MM-DD-YYYY (USA)


# ─────────────────────────────────────────────────────────────────────────────
# GENERAR CLIENTES (200 filas)
# ─────────────────────────────────────────────────────────────────────────────
print("Generando clientes.csv...")
quality_issues = {"clientes": [], "ventas": [], "productos": []}

clientes = []
base_date = datetime.date(2022, 1, 1)
for i in range(1, 201):
    cid = f"CLI{i:03d}"
    nombre = NOMBRES[(i - 1) % len(NOMBRES)]
    
    # ~15% emails vacíos (problema de calidad)
    if i % 7 == 0:
        email = ""
        quality_issues["clientes"].append(f"CLI{i:03d}: email vacío")
    else:
        email_local = nombre.lower().replace(" ", ".").replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u").replace("ñ","n")
        email = f"{email_local}{random.randint(1,99)}@mail.com"
    
    ciudad_base = CIUDADES_BASE[i % len(CIUDADES_BASE)]
    ciudad = ciudad_con_variacion(ciudad_base, i)
    if ciudad != ciudad_base:
        quality_issues["clientes"].append(f"CLI{i:03d}: ciudad '{ciudad}' (debería ser '{ciudad_base}')")
    
    # ~10% tipo_cliente nulo (problema de calidad)
    if i % 10 == 0:
        tipo = ""
        quality_issues["clientes"].append(f"CLI{i:03d}: tipo_cliente vacío")
    else:
        tipo = random.choice(["Regular", "Regular", "Regular", "Premium", "Inactivo"])
    
    dias_offset = random.randint(0, 1000)
    fecha_reg = base_date + datetime.timedelta(days=dias_offset)
    
    clientes.append({
        "id_cliente": cid,
        "nombre": nombre,
        "email": email,
        "ciudad": ciudad,
        "tipo_cliente": tipo,
        "fecha_registro": fecha_reg.strftime("%Y-%m-%d")
    })

with open(SAMPLE_DIR / "clientes.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id_cliente","nombre","email","ciudad","tipo_cliente","fecha_registro"])
    writer.writeheader()
    writer.writerows(clientes)
print(f"  ✓ {len(clientes)} clientes generados")


# ─────────────────────────────────────────────────────────────────────────────
# GENERAR PRODUCTOS (50 filas)
# ─────────────────────────────────────────────────────────────────────────────
print("Generando productos.csv...")
productos = []
pid = 1
for cat, items in PRODUCTOS_POR_CAT.items():
    for nombre_prod, precio in items:
        prod_id = f"PRD{pid:03d}"
        margen = round(random.uniform(0.15, 0.55), 2)
        
        # ~20% categorías con espacio al inicio/final (problema de calidad)
        if pid % 5 == 0:
            cat_str = f" {cat} "
            quality_issues["productos"].append(f"PRD{pid:03d}: categoría con espacios '{cat_str}'")
        else:
            cat_str = cat
        
        productos.append({
            "id_producto": prod_id,
            "nombre": nombre_prod,
            "categoria": cat_str,
            "precio": precio,
            "margen": margen
        })
        pid += 1

with open(SAMPLE_DIR / "productos.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id_producto","nombre","categoria","precio","margen"])
    writer.writeheader()
    writer.writerows(productos)
print(f"  ✓ {len(productos)} productos generados")


# ─────────────────────────────────────────────────────────────────────────────
# GENERAR VENTAS (700 filas + ~30 duplicados = ~730 total)
# ─────────────────────────────────────────────────────────────────────────────
print("Generando ventas.csv...")
ventas_base = []
start_date = datetime.date(2023, 1, 1)
end_date = datetime.date(2025, 12, 31)
delta_days = (end_date - start_date).days

for i in range(1, 701):
    vid = f"VTA{i:04d}"
    cid = f"CLI{random.randint(1, 200):03d}"
    prod = random.choice(productos)
    dias = random.randint(0, delta_days)
    fecha = start_date + datetime.timedelta(days=dias)
    cantidad = random.randint(1, 5)
    precio_unitario = prod["precio"]
    total = round(cantidad * precio_unitario, 2)
    
    # ~4% totales negativos (errores de devolución sin nota de crédito)
    if i % 25 == 0:
        total = -abs(total)
        quality_issues["ventas"].append(f"VTA{i:04d}: total negativo ({total})")
    
    metodo = random.choice(METODOS_PAGO)
    
    # Formato de fecha con variación intencional
    fecha_str = fecha_con_variacion(fecha, i)
    
    ventas_base.append({
        "id_venta": vid,
        "id_cliente": cid,
        "id_producto": prod["id_producto"],
        "fecha": fecha_str,
        "cantidad": cantidad,
        "total": total,
        "metodo_pago": metodo
    })

# Insertar ~30 duplicados exactos (problema de calidad)
duplicados_insertados = 0
indices_dup = random.sample(range(0, 200), 30)
ventas_con_dups = list(ventas_base)
for idx in sorted(indices_dup, reverse=True):
    ventas_con_dups.insert(idx + 1, dict(ventas_base[idx]))
    duplicados_insertados += 1
    quality_issues["ventas"].append(f"Duplicado de {ventas_base[idx]['id_venta']}")

with open(SAMPLE_DIR / "ventas.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id_venta","id_cliente","id_producto","fecha","cantidad","total","metodo_pago"])
    writer.writeheader()
    writer.writerows(ventas_con_dups)
print(f"  ✓ {len(ventas_con_dups)} filas de ventas generadas ({duplicados_insertados} duplicados intencionados)")


# ─────────────────────────────────────────────────────────────────────────────
# RESUMEN DE PROBLEMAS DE CALIDAD
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "="*60)
print("RESUMEN DE PROBLEMAS DE CALIDAD INSERTADOS:")
print("="*60)

print(f"\n📋 CLIENTES ({sum(1 for c in quality_issues['clientes'] if 'email' in c)} emails vacíos, "
      f"{sum(1 for c in quality_issues['clientes'] if 'tipo_cliente' in c)} tipo_cliente nulos, "
      f"{sum(1 for c in quality_issues['clientes'] if 'ciudad' in c)} ciudades con capitalización incorrecta):")
for issue in quality_issues["clientes"][:10]:
    print(f"  • {issue}")
if len(quality_issues["clientes"]) > 10:
    print(f"  ... y {len(quality_issues['clientes']) - 10} más")

print(f"\n📋 PRODUCTOS ({len(quality_issues['productos'])} categorías con espacios al inicio/final):")
for issue in quality_issues["productos"][:5]:
    print(f"  • {issue}")

print(f"\n📋 VENTAS ({duplicados_insertados} duplicados, "
      f"{sum(1 for v in quality_issues['ventas'] if 'negativo' in v)} totales negativos, "
      f"3 formatos de fecha mezclados):")
for issue in [v for v in quality_issues["ventas"] if "negativo" in v][:5]:
    print(f"  • {issue}")
print(f"  • {duplicados_insertados} filas duplicadas distribuidas")

print("\n✅ Dataset generado exitosamente en:", SAMPLE_DIR)
print(f"   - clientes.csv: 200 filas")
print(f"   - productos.csv: 50 filas")
print(f"   - ventas.csv: {len(ventas_con_dups)} filas (700 originales + {duplicados_insertados} duplicados)")
