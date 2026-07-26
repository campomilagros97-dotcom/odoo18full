# Moto ERP - Datos de Ejemplo (Venezuela)

Este módulo gestiona la carga automatizada de datos maestros y la configuración fiscal inicial para el entorno Odoo 18 en Venezuela.

## 🚀 Funcionalidades Principales

- **Plan Único de Cuentas (PUC)**: Carga imperativa de cuentas contables venezolanas.
- **Configuración Multimoneda**: Activación de VES (Bolívares) y USD (Dólares), con tasas BCV.
- **Automatización Fiscal**: Configuración de impuestos IVA (16%, 8%, 31%, Exento) e IGTF (3%).
- **Ganchos de Inicialización (Hooks)**: Configuración automática de la compañía y enlaces contables críticos.
- **Maestro del Punto de Venta**: Métodos de pago y configuraciones base para el POS.

## ⚙️ Configuración Automática (Post-Init Hook)

El módulo inyecta configuraciones clave de forma inteligente (Set-if-Empty), respetando cambios manuales previos:

1.  **Moneda Base**: Establece el **VES (Bolívar)** como moneda de la compañía.
2.  **Impuestos por Defecto**: Configura IVA 16% en Ventas y Compras.
3.  **Diferencia en Cambio**: Enlaza automáticamente las cuentas de ganancia/pérdida por fluctuación de tasa (PUC 4.2.01.02 y 6.2.01.02).
4.  **Categorías de Producto**: Mapea las cuentas de Ingreso y Costo de Ventas a todas las categorías existentes.
5.  **Propiedades Globales (CxC/CxP)**: Establece las cuentas 1.1.03.01 (CxC Clientes) y 2.1.01.01 (CxP Proveedores) como predeterminadas para nuevos contactos.

## 📊 Sincronización de Cuentas (PUC)

El sistema garantiza que los diarios y procesos fiscales estén vinculados a los códigos contables correctos:

| Código PUC | Nombre de la Cuenta | Uso en el Sistema |
| :--- | :--- | :--- |
| **1.1.01.01** | Caja Fuerte (Bs.) | Diario de Efectivo Bs. |
| **1.1.01.03** | Caja Efectivo Divisas ($) | Diario de Efectivo USD (IGTF) |
| **1.1.02.01** | Bancos Nacionales (Bs.) | Diario de Banco / Pago Móvil |
| **1.1.02.02** | Bancos Nacionales Divisas ($) | Diario de Banco USD |
| **2.1.03.03** | IGTF por Pagar (3%) | Impuesto IGTF 3% (Ventas/Compras) |

## 🛠 Asistente de Carga (Master Loader)

Se incluye un asistente (`wizard.master.loader`) que permite recargar o actualizar los maestros bajo demanda:
- Impuestos y Posiciones Fiscales.
- Productos y Categorías.
- Métodos de Pago del Punto de Venta.
- Secuencias de Facturación y Retenciones.

## 📝 Notas de Desarrollo
- El módulo utiliza `pre_init_hook` para crear diarios antes de cargar el XML y evitar errores de validación de cuentas en Odoo 18.
- Las cuentas se sincronizan mediante `xml_id` para permitir actualizaciones seguras sin duplicados.
