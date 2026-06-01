#!/usr/bin/env python
import argparse
import json
import sys
import os
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from image_processor import apply_image_watermark, apply_text_watermark, batch_watermark_images, batch_text_watermark_images, resize_image, bulk_resize_images, bulk_crop_images

# Setup logging
LOG_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

log_file = os.path.join(LOG_DIR, f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)

def validate_operation(operation):
    """Validate operation name"""
    valid_ops = ['watermark_image', 'watermark_text', 'resize', 'crop']
    if operation not in valid_ops:
        raise ValueError(f"Invalid operation '{operation}'. Valid options: {', '.join(valid_ops)}")

def process_watermark_image(input_path, watermark_file, output_folder, position, opacity, batch=False):
    """Process single or batch image watermark"""
    logger.info(f"Processing watermark_image: input={input_path}, watermark={watermark_file}, batch={batch}, position={position}, opacity={opacity}")
    
    if not os.path.isfile(watermark_file):
        raise ValueError(f"Watermark file does not exist: {watermark_file}")
    if not os.path.isdir(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    if batch:
        # Batch processing - input is a folder
        if not os.path.isdir(input_path):
            raise ValueError(f"Input folder does not exist: {input_path}")
        total = 0
        for progress in batch_watermark_images(input_path, watermark_file, output_folder, position, opacity):
            total = progress['total']
            print(json.dumps({
                "type": "progress",
                "current": progress['current'],
                "total": progress['total']
            }), flush=True)
        # Send final progress update to show 100%
        print(json.dumps({
            "type": "progress",
            "current": total,
            "total": total
        }), flush=True)
        print(json.dumps({
            "type": "done",
            "count": total
        }), flush=True)
    else:
        # Single file processing
        if not os.path.isfile(input_path):
            raise ValueError(f"Input file does not exist: {input_path}")
        
        filename = os.path.splitext(os.path.basename(input_path))[0] + '.jpg'
        output_path = os.path.join(output_folder, filename)
        
        apply_image_watermark(input_path, watermark_file, output_path, position, opacity)
        
        print(json.dumps({
            "type": "done",
            "path": output_path,
            "count": 1
        }), flush=True)

def process_watermark_text(input_path, output_folder, text, position, font_size, opacity, color, batch=False):
    """Process single or batch text watermark"""
    logger.info(f"Processing watermark_text: input={input_path}, text='{text}', batch={batch}, font_size={font_size}, position={position}")
    
    if not os.path.isdir(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    if batch:
        # Batch processing - input is a folder
        if not os.path.isdir(input_path):
            raise ValueError(f"Input folder does not exist: {input_path}")
        total = 0
        for progress in batch_text_watermark_images(input_path, output_folder, text, position, font_size, opacity, color):
            total = progress['total']
            print(json.dumps({
                "type": "progress",
                "current": progress['current'],
                "total": progress['total']
            }), flush=True)
        # Send final progress update to show 100%
        print(json.dumps({
            "type": "progress",
            "current": total,
            "total": total
        }), flush=True)
        print(json.dumps({
            "type": "done",
            "count": total
        }), flush=True)
    else:
        # Single file processing
        if not os.path.isfile(input_path):
            raise ValueError(f"Input file does not exist: {input_path}")
        
        filename = os.path.splitext(os.path.basename(input_path))[0] + '.jpg'
        output_path = os.path.join(output_folder, filename)
        
        apply_text_watermark(input_path, output_path, text, position, font_size, opacity, color)
        
        print(json.dumps({
            "type": "done",
            "path": output_path,
            "count": 1
        }), flush=True)

def process_resize(input_path, output_folder, width, height, maintain_aspect=True, batch=False):
    """Process single or batch resize"""
    logger.info(f"Processing resize: input={input_path}, batch={batch}, size={width}x{height}, maintain_aspect={maintain_aspect}")
    
    if not os.path.isdir(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    if batch:
        # Batch processing - input is a folder
        if not os.path.isdir(input_path):
            raise ValueError(f"Input folder does not exist: {input_path}")
        total = 0
        skipped = 0
        for progress in bulk_resize_images(input_path, output_folder, width, height, maintain_aspect):
            total = progress['total']
            skipped = progress['skipped']
            print(json.dumps({
                "type": "progress",
                "current": progress['current'],
                "total": progress['total'],
                "skipped": progress['skipped']
            }), flush=True)
        # Send final progress update to show 100%
        print(json.dumps({
            "type": "progress",
            "current": total,
            "total": total,
            "skipped": skipped
        }), flush=True)
        print(json.dumps({
            "type": "done",
            "count": total,
            "skipped": skipped
        }), flush=True)
    else:
        # Single file processing
        if not os.path.isfile(input_path):
            raise ValueError(f"Input file does not exist: {input_path}")
        
        filename = os.path.splitext(os.path.basename(input_path))[0] + '.jpg'
        output_path = os.path.join(output_folder, filename)
        
        resize_image(input_path, output_path, width, height, maintain_aspect)
        
        print(json.dumps({
            "type": "done",
            "path": output_path,
            "count": 1
        }), flush=True)

def process_crop(input_folder, output_folder, crop_width, crop_height, crop_type):
    """Process bulk crop"""
    logger.info(f"Processing crop: input={input_folder}, output={output_folder}, size={crop_width}x{crop_height}, type={crop_type}")
    
    if not os.path.isdir(input_folder):
        raise ValueError(f"Input folder does not exist: {input_folder}")
    if not os.path.isdir(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    total_count = 0
    skipped_count = 0
    
    for progress in bulk_crop_images(input_folder, output_folder, crop_width, crop_height, crop_type):
        total_count = progress['total']
        skipped_count = progress['skipped']
        print(json.dumps({
            "type": "progress",
            "current": progress['current'],
            "total": progress['total'],
            "skipped": progress['skipped']
        }), flush=True)
    
    # Send final progress update to show 100%
    print(json.dumps({
        "type": "progress",
        "current": total_count,
        "total": total_count,
        "skipped": skipped_count
    }), flush=True)
    print(json.dumps({
        "type": "done",
        "count": total_count,
        "skipped": skipped_count
    }), flush=True)

def main():
    parser = argparse.ArgumentParser(description='Image manipulation CLI')
    parser.add_argument('--operation', required=True, help='Operation: watermark_image, watermark_text, resize, crop')
    parser.add_argument('--input', required=True, help='Input file or folder')
    parser.add_argument('--output', required=True, help='Output file or folder')
    parser.add_argument('--watermark', help='Watermark file path (for watermark_image)')
    parser.add_argument('--text', help='Watermark text (for watermark_text)')
    parser.add_argument('--position', default='bottom-right', help='Position: top-left, top-right, center, bottom-left, bottom-right')
    parser.add_argument('--opacity', type=int, default=100, help='Opacity percentage (0-100)')
    parser.add_argument('--font-size', type=int, default=50, help='Font size in pixels')
    parser.add_argument('--color', default='#ffffff', help='Text color in hex format')
    parser.add_argument('--width', type=int, help='Width in pixels (for resize/crop)')
    parser.add_argument('--height', type=int, help='Height in pixels (for resize/crop)')
    parser.add_argument('--maintain-aspect', type=bool, default=True, help='Maintain aspect ratio (for resize)')
    parser.add_argument('--crop-type', default='center', help='Crop type: center or remove-edges')
    parser.add_argument('--batch', type=bool, default=False, help='Batch processing (input is folder)')

    args = parser.parse_args()

    try:
        # Validate operation
        validate_operation(args.operation)
        
        # Validate opacity
        if not 0 <= args.opacity <= 100:
            raise ValueError(f"Opacity must be between 0 and 100, got {args.opacity}")
        
        # Route to operation handler
        if args.operation == 'watermark_image':
            if not args.watermark:
                raise ValueError("--watermark is required for watermark_image operation")
            process_watermark_image(args.input, args.watermark, args.output, args.position, args.opacity, args.batch)
        
        elif args.operation == 'watermark_text':
            if not args.text:
                raise ValueError("--text is required for watermark_text operation")
            if args.font_size < 1 or args.font_size > 200:
                raise ValueError(f"Font size must be between 1 and 200, got {args.font_size}")
            process_watermark_text(args.input, args.output, args.text, args.position, args.font_size, args.opacity, args.color, args.batch)
        
        elif args.operation == 'resize':
            if not args.width or not args.height:
                raise ValueError("--width and --height are required for resize operation")
            if args.width < 1 or args.height < 1:
                raise ValueError(f"Width and height must be positive, got {args.width}x{args.height}")
            process_resize(args.input, args.output, args.width, args.height, args.maintain_aspect, args.batch)
        
        elif args.operation == 'crop':
            if not args.width or not args.height:
                raise ValueError("--width and --height are required for crop operation")
            if args.width < 1 or args.height < 1:
                raise ValueError(f"Width and height must be positive, got {args.width}x{args.height}")
            process_crop(args.input, args.output, args.width, args.height, args.crop_type)

    except Exception as e:
        logger.error(f"Operation failed: {str(e)}", exc_info=True)
        print(json.dumps({
            "type": "error",
            "message": str(e)
        }), flush=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
