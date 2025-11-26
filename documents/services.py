"""
Document processing service for extracting data from PDFs,
generating purchase orders, and validating receipts
"""
import os
import json
from io import BytesIO
from datetime import datetime
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
import pdfplumber
import PyPDF2
try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = bool(settings.OPENAI_API_KEY)
    if OPENAI_AVAILABLE:
        openai.api_key = settings.OPENAI_API_KEY
except ImportError:
    OPENAI_AVAILABLE = False


class DocumentProcessor:
    """
    Service class for processing procurement documents
    """
    
    def extract_text_from_pdf(self, file_path):
        """
        Extract text from PDF using pdfplumber (primary) and PyPDF2 (fallback)
        """
        text = ""
        
        try:
            # Try pdfplumber first (better for structured documents)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"pdfplumber extraction failed: {e}")
        
        # Fallback to PyPDF2
        if not text:
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
            except Exception as e:
                print(f"PyPDF2 extraction failed: {e}")
        
        return text
    
    def extract_proforma_data(self, proforma_file):
        """
        Extract key data from proforma invoice/quotation
        Returns dict with vendor, items, prices, terms
        """
        file_path = proforma_file.path if hasattr(proforma_file, 'path') else proforma_file
        
        # Extract text
        text = self.extract_text_from_pdf(file_path)
        
        if not text:
            return {
                'success': False,
                'error': 'Could not extract text from document'
            }
        
        # Use OpenAI if available for better extraction
        if OPENAI_AVAILABLE:
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert at extracting structured data from invoices and quotations. Extract vendor name, items with descriptions and prices, total amount, payment terms, and delivery terms. Return JSON format."
                        },
                        {
                            "role": "user",
                            "content": f"Extract structured data from this document:\n\n{text[:4000]}"
                        }
                    ],
                    temperature=0.3
                )
                
                extracted_data = json.loads(response.choices[0].message.content)
                return {
                    'success': True,
                    'data': extracted_data,
                    'raw_text': text[:500]  # Store first 500 chars for reference
                }
            except Exception as e:
                print(f"OpenAI extraction failed: {e}")
        
        # Fallback: simple text parsing
        # This is a basic implementation - in production, use more sophisticated parsing
        data = {
            'vendor': self._extract_vendor_name(text),
            'items': self._extract_items(text),
            'total_amount': self._extract_total_amount(text),
            'terms': self._extract_terms(text),
            'raw_text': text[:500]
        }
        
        return {
            'success': True,
            'data': data
        }
    
    def generate_purchase_order(self, purchase_request):
        """
        Generate a Purchase Order document when request is fully approved
        Returns the file path of generated PO
        """
        try:
            # Create PO content
            po_data = {
                'po_number': f"PO-{purchase_request.id}-{datetime.now().strftime('%Y%m%d')}",
                'date': datetime.now().strftime('%Y-%m-%d'),
                'vendor': 'To be determined',
                'request_title': purchase_request.title,
                'description': purchase_request.description,
                'amount': str(purchase_request.amount),
                'items': [
                    {
                        'description': item.description,
                        'quantity': item.quantity,
                        'unit_price': str(item.unit_price),
                        'total': str(item.total_price)
                    }
                    for item in purchase_request.items.all()
                ],
                'requested_by': purchase_request.created_by.get_full_name() or purchase_request.created_by.username,
                'approved_by_level_1': purchase_request.level_1_approved_by.get_full_name() if purchase_request.level_1_approved_by else 'N/A',
                'approved_by_level_2': purchase_request.level_2_approved_by.get_full_name() if purchase_request.level_2_approved_by else 'N/A',
            }
            
            # Generate PO as JSON (in production, generate PDF)
            po_content = self._generate_po_content(po_data)
            
            # Save PO file
            filename = f"PO_{po_data['po_number']}.txt"
            po_file = ContentFile(po_content.encode('utf-8'), name=filename)
            
            # Save to purchase_request
            path = default_storage.save(f'purchase_orders/{filename}', po_file)
            return path
            
        except Exception as e:
            print(f"Error generating PO: {e}")
            return None
    
    def validate_receipt(self, purchase_request):
        """
        Validate receipt against purchase order
        Compares items, prices, and seller information
        """
        if not purchase_request.receipt:
            return {
                'valid': False,
                'error': 'No receipt file found'
            }
        
        if not purchase_request.purchase_order:
            return {
                'valid': False,
                'error': 'No purchase order found for comparison'
            }
        
        receipt_file = purchase_request.receipt
        receipt_path = receipt_file.path if hasattr(receipt_file, 'path') else receipt_file
        
        # Extract receipt data
        receipt_text = self.extract_text_from_pdf(receipt_path)
        
        if not receipt_text:
            return {
                'valid': False,
                'error': 'Could not extract text from receipt'
            }
        
        # Read PO data
        po_path = purchase_request.purchase_order.path if hasattr(purchase_request.purchase_order, 'path') else purchase_request.purchase_order
        po_text = ""
        try:
            with open(po_path, 'r') as f:
                po_text = f.read()
        except:
            pass
        
        # Compare using AI if available
        if OPENAI_AVAILABLE:
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert at validating receipts against purchase orders. Compare items, prices, vendor/seller name, and total amounts. Return JSON with validation result, discrepancies found, and whether receipt is valid."
                        },
                        {
                            "role": "user",
                            "content": f"Purchase Order:\n{po_text[:2000]}\n\nReceipt:\n{receipt_text[:2000]}\n\nValidate the receipt against the PO."
                        }
                    ],
                    temperature=0.3
                )
                
                validation_result = json.loads(response.choices[0].message.content)
                return validation_result
            except Exception as e:
                print(f"OpenAI validation failed: {e}")
        
        # Fallback: basic validation
        discrepancies = []
        
        # Check amount
        po_amount = purchase_request.amount
        receipt_amount = self._extract_total_amount(receipt_text)
        
        if receipt_amount and abs(float(receipt_amount) - float(po_amount)) > 0.01:
            discrepancies.append(f"Amount mismatch: PO ${po_amount} vs Receipt ${receipt_amount}")
        
        return {
            'valid': len(discrepancies) == 0,
            'discrepancies': discrepancies,
            'message': 'Receipt validated' if len(discrepancies) == 0 else 'Discrepancies found'
        }
    
    # Helper methods for text extraction
    def _extract_vendor_name(self, text):
        """Extract vendor name from text (basic implementation)"""
        # Look for common patterns
        lines = text.split('\n')
        for line in lines[:10]:  # Check first 10 lines
            if any(keyword in line.lower() for keyword in ['vendor', 'supplier', 'company', 'ltd', 'inc']):
                return line.strip()
        return "Unknown Vendor"
    
    def _extract_items(self, text):
        """Extract items from text (basic implementation)"""
        items = []
        lines = text.split('\n')
        for line in lines:
            # Look for lines with numbers (potential prices)
            if any(char.isdigit() for char in line) and '$' in line:
                items.append({'description': line.strip(), 'price': '0.00'})
        return items[:10]  # Return max 10 items
    
    def _extract_total_amount(self, text):
        """Extract total amount from text"""
        import re
        # Look for patterns like $1234.56, Total: $1234.56, etc.
        patterns = [
            r'total[:\s]*\$?([\d,]+\.?\d*)',
            r'\$([\d,]+\.?\d*)',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                try:
                    amount = matches[-1].replace(',', '')
                    return float(amount)
                except:
                    pass
        return None
    
    def _extract_terms(self, text):
        """Extract payment and delivery terms"""
        terms = {}
        text_lower = text.lower()
        
        if 'net 30' in text_lower or '30 days' in text_lower:
            terms['payment'] = 'Net 30'
        elif 'net 15' in text_lower or '15 days' in text_lower:
            terms['payment'] = 'Net 15'
        else:
            terms['payment'] = 'To be determined'
        
        return terms
    
    def _generate_po_content(self, po_data):
        """Generate PO document content"""
        content = f"""
PURCHASE ORDER
==============

PO Number: {po_data['po_number']}
Date: {po_data['date']}

Vendor: {po_data['vendor']}

Request Details:
---------------
Title: {po_data['request_title']}
Description: {po_data['description']}
Total Amount: ${po_data['amount']}

Items:
------
"""
        for idx, item in enumerate(po_data['items'], 1):
            content += f"{idx}. {item['description']}\n"
            content += f"   Quantity: {item['quantity']}\n"
            content += f"   Unit Price: ${item['unit_price']}\n"
            content += f"   Total: ${item['total']}\n\n"
        
        content += f"""
Approvals:
----------
Requested By: {po_data['requested_by']}
Approved By Level 1: {po_data['approved_by_level_1']}
Approved By Level 2: {po_data['approved_by_level_2']}

---
This is an automatically generated Purchase Order.
"""
        return content

