# Document Processor

Worker de procesamiento de documentos con garantías de exactamente una entrega por documento.

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

### Procesar un documento
```bash
python main.py process <id>
```

### Inspeccionar el estado de un documento
```bash
python main.py status <id>
```

### Procesar un lote de documentos
```bash
python main.py batch

python main.py batch --count 20 --prefix factura
python main.py batch -n 20 -p factura
```

## Tests

```bash
python -m pytest -v
```
