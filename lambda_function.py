import json
import boto3
import uuid
from decimal import Decimal

# --- Conexión con DynamoDB ---
dynamodb = boto3.resource('dynamodb', region_name='us-east-2')
tabla = dynamodb.Table('productos')


def lambda_handler(event, context):
    print(json.dumps(event))  # 👀 útil para depuración en CloudWatch

    http_method = event["requestContext"]["http"]["method"]
    path = event["rawPath"]
    path_params = event.get("pathParameters") or {}
    body = json.loads(event.get("body", "{}")) if event.get("body") else {}

    # --- CREAR PRODUCTO (POST /producto) ---
    if http_method == "POST" and path.endswith("/producto"):
        id_producto = str(uuid.uuid4())
        nombre = body.get("nombre")
        categoria = body.get("categoria")
        precio = body.get("precio")

        if not nombre or not categoria or not precio:
            return response(400, {"mensaje": "Faltan campos requeridos: nombre, categoria y precio"})

        tabla.put_item(Item={
            "id_producto": id_producto,
            "nombre": nombre,
            "categoria": categoria,
            "precio": Decimal(str(precio))  # DynamoDB usa Decimal para números
        })

        return response(200, {"mensaje": "Producto creado exitosamente", "id_producto": id_producto})

    # --- OBTENER PRODUCTO(S) (GET /producto o GET /producto/{id}) ---
    elif http_method == "GET":
        if path_params and "id" in path_params:
            id_producto = path_params["id"]
            resultado = tabla.get_item(Key={"id_producto": id_producto})
            if "Item" in resultado:
                return response(200, resultado["Item"])
            else:
                return response(404, {"mensaje": "Producto no encontrado"})

        elif path.endswith("/producto"):
            resultado = tabla.scan()
            return response(200, resultado.get("Items", []))
        else:
            return response(400, {"mensaje": "Ruta GET no válida"})

    # --- ACTUALIZAR PRODUCTO (PUT /producto/{id}) ---
    elif http_method == "PUT" and path_params and "id" in path_params:
        id_producto = path_params["id"]
        nombre = body.get("nombre")
        categoria = body.get("categoria")
        precio = body.get("precio")

        if not (nombre or categoria or precio):
            return response(400, {"mensaje": "Debe proporcionar al menos un campo para actualizar"})

        update_expression = "set "
        expression_values = {}

        if nombre:
            update_expression += "nombre = :n, "
            expression_values[":n"] = nombre
        if categoria:
            update_expression += "categoria = :c, "
            expression_values[":c"] = categoria
        if precio:
            update_expression += "precio = :p, "
            expression_values[":p"] = Decimal(str(precio))

        update_expression = update_expression.rstrip(", ")

        tabla.update_item(
            Key={"id_producto": id_producto},
            UpdateExpression=update_expression,
            ExpressionAttributeValues=expression_values
        )

        return response(200, {"mensaje": "Producto actualizado correctamente"})

    # --- ELIMINAR PRODUCTO (DELETE /producto/{id}) ---
    elif http_method == "DELETE" and path_params and "id" in path_params:
        id_producto = path_params["id"]
        tabla.delete_item(Key={"id_producto": id_producto})
        return response(200, {"mensaje": "Producto eliminado correctamente"})

    # --- RUTA INVÁLIDA ---
    else:
        return response(400, {"mensaje": "Solicitud no válida o ruta incorrecta"})


# --- Conversión segura de Decimal a JSON ---
def decimal_default(obj):
    if isinstance(obj, Decimal):
        if obj % 1 == 0:
            return int(obj)
        else:
            return float(obj)
    raise TypeError


# --- Respuesta estándar con CORS y JSON ---
def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",  # Permite peticiones desde cualquier dominio
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body, ensure_ascii=False, default=decimal_default)
    }
