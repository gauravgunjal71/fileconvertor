from django.http import HttpResponse
from django.shortcuts import render, redirect
import img2pdf
import string
import random
import os
import io
import csv
import base64
import pdfplumber
import pypdfium2 as pdfium
from zipfile import ZipFile


# Create your views here.
def home(request):
    return render(request, 'index.html')


def pdf_view(request):
    with open('./convertor/sample_10.pdf', 'rb') as pdf:
        response = HttpResponse(pdf.read(), content_type='application/pdf')
        response['Content-Disposition'] = 'inline'
        return response


def jpgToPdf(request):
    # img2pdf pip

    if request.method == "POST":
        # creating random folder name for each user
        res = ''.join(random.choice(string.ascii_lowercase) for x in range(10))
        path_to_upload = os.path.join('./convertor/static/uploaded_files/jpg2pdf', str(res))
        os.makedirs(path_to_upload)
        files = request.FILES
        files_list = []
        for file in files.getlist('files'):
            files_list.append(file)

        a4inpt = (img2pdf.mm_to_pt(210), img2pdf.mm_to_pt(297))
        layout_fun = img2pdf.get_layout_fun(a4inpt)
        with open(path_to_upload + "/sample.pdf", "wb") as f:
            f.write(img2pdf.convert(files_list, layout_fun=layout_fun))
        os.rename(path_to_upload + "/sample.pdf", path_to_upload + "/sample.txt")
        return render(request, 'jpgtopdf.html', {'url': str(res)})
    return render(request, 'jpgtopdf.html')


def pdftojpg(request):
    # pdf2image

    if request.method == "POST":
        # creating random folder name for each user
        res = ''.join(random.choice(string.ascii_lowercase) for x in range(10))
        path_to_upload = os.path.join('./convertor/static/uploaded_files/pdf2jpg', str(res))
        os.makedirs(path_to_upload)
        files = request.FILES
        for file in files.getlist('files'):
            with open(path_to_upload + '/sample.pdf', 'wb+') as f:
                for chunk in file.chunks():
                    f.write(chunk)

        pdf = pdfium.PdfDocument(path_to_upload + '/sample.pdf')
        with ZipFile(path_to_upload + '/sample.zip', 'w') as zipObj:
            for i, page in enumerate(pdf):
                buf = io.BytesIO()
                page.render(scale=500 / 72).to_pil().save(buf, "JPEG")  # 500 dpi, as before
                zipObj.writestr("page%d.jpg" % i, buf.getvalue())
        pdf.close()  # release the file so Windows lets us delete it
        os.remove(path_to_upload + "/sample.pdf")
        os.rename(path_to_upload + "/sample.zip", path_to_upload + "/sample.txt")
        return render(request, 'pdftojpg.html', {'url': str(res)})
    return render(request, 'pdftojpg.html')



def pdftableextract(request):
    if request.method == "POST":
        upload = request.FILES.get('files')
        if upload is None:
            return render(request, 'pdftable.html', {'error': 'Please choose a PDF file.'})
        try:
            with pdfplumber.open(upload) as pdf:
                # shortcut: default settings find tables drawn with ruled lines; borderless ones need table_settings={"vertical_strategy": "text", ...}
                tables = [t for page in pdf.pages for t in page.extract_tables()]
        except Exception:
            return render(request, 'pdftable.html', {'error': 'Could not read that file as a PDF.'})
        if not tables:
            return render(request, 'pdftable.html', {'error': 'No tables found in this PDF.'})
        zip_buf = io.BytesIO()
        with ZipFile(zip_buf, 'w') as zf:
            for i, rows in enumerate(tables):
                buf = io.StringIO()
                csv.writer(buf).writerows(rows)
                # utf-8-sig so Excel reads accents correctly; data URLs mean nothing is stored on the server
                csv_bytes = buf.getvalue().encode('utf-8-sig')
                zf.writestr('table%d.csv' % (i + 1), csv_bytes)
                tables[i] = {'rows': rows, 'csv_url': 'data:text/csv;base64,' + base64.b64encode(csv_bytes).decode()}
        zip_url = 'data:application/zip;base64,' + base64.b64encode(zip_buf.getvalue()).decode()
        return render(request, 'pdftable.html', {'tables_extracted': tables, 'zip_url': zip_url})
    return render(request, 'pdftable.html')
