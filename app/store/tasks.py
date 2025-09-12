# # store/tasks.py
# from celery import shared_task
# from store.models import DataUpload, Product, Brand
# from openpyxl import load_workbook
# from django.db import transaction

# CHUNK_SIZE = 100

# @shared_task
# def process_excel_task(upload_id):
#     upload = DataUpload.objects.get(id=upload_id)
#     try:
#         wb = load_workbook(filename=upload.file.path, read_only=True)
#         ws = wb.active

#         row_count = 0
#         products_to_create = []

#         for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
#             if i == 1:  # skip header
#                 continue

#             sku = str(row[0]).strip() if row[0] else None
#             name = str(row[1]).strip() if row[1] else ""
#             marketer = str(row[2]).strip() if row[2] else ""
#             description = str(row[3]).strip() if row[3] else ""
#             package_details = str(row[4]).strip() if row[4] else ""
#             price = float(row[5]) if row[5] else 0.0

#             if not sku:  # skip invalid rows
#                 continue

#             products_to_create.append(
#                 Product(
#                     sku=sku,
#                     name=name,
#                     marketer=marketer,
#                     description=description,
#                     package_details=package_details,
#                     price=price,
#                     old_price=0.0,
#                     is_active=True,
#                 )
#             )
#             row_count += 1

#             # Bulk insert in chunks
#             if len(products_to_create) >= CHUNK_SIZE:
#                 with transaction.atomic():
#                     Product.objects.bulk_create(products_to_create, ignore_conflicts=True)
#                 products_to_create = []

#         # Insert remaining products
#         if products_to_create:
#             with transaction.atomic():
#                 Product.objects.bulk_create(products_to_create, ignore_conflicts=True)

#         upload.processed_rows = row_count
#         upload.status = "done"
#         upload.save()

#     except Exception as e:
#         upload.status = "failed"
#         upload.save()
#         raise e


from celery import shared_task
from store.models import DataUpload, Product, Brand
from openpyxl import load_workbook
from django.db import transaction

CHUNK_SIZE = 100

@shared_task
def process_excel_task(upload_id):
    upload = DataUpload.objects.get(id=upload_id)
    try:
        wb = load_workbook(filename=upload.file.path, read_only=True)
        ws = wb.active

        row_count = 0
        products_to_create = []

        for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if i == 1:  # skip header
                continue

            sku = str(row[0]).strip() if row[0] else None
            name = str(row[1]).strip() if row[1] else ""
            marketer = str(row[2]).strip() if row[2] else ""
            description = str(row[3]).strip() if row[3] else ""
            package_details = str(row[4]).strip() if row[4] else ""
            price = float(row[5]) if row[5] else 0.0

            if not sku:  # skip invalid rows
                continue

            # ✅ Ensure brand exists (marketer used as brand name)
            brand = None
            if marketer:
                brand, _ = Brand.objects.get_or_create(name=marketer)

            products_to_create.append(
                Product(
                    sku=sku,
                    name=name,
                    marketer=marketer,     # keep marketer if you want
                    description=description,
                    package_details=package_details,
                    price=price,
                    old_price=0.0,
                    is_active=True,
                    brand=brand           
                )
            )
            row_count += 1

            # Bulk insert in chunks
            if len(products_to_create) >= CHUNK_SIZE:
                with transaction.atomic():
                    Product.objects.bulk_create(products_to_create, ignore_conflicts=True)
                products_to_create = []

        # Insert remaining products
        if products_to_create:
            with transaction.atomic():
                Product.objects.bulk_create(products_to_create, ignore_conflicts=True)

        upload.processed_rows = row_count
        upload.status = "done"
        upload.save()

    except Exception as e:
        upload.status = "failed"
        upload.save()
        raise e
