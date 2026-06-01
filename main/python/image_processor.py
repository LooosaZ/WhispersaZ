from PIL import Image, ImageDraw, ImageFont
import os
import logging

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}

def get_image_files(folder_path):
    # """Get all supported image files from a folder"""
    images = []
    try:
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                if os.path.splitext(file)[1].lower() in SUPPORTED_FORMATS:
                    images.append(os.path.join(root, file))
        logger.info(f"Found {len(images)} images in {folder_path}")
        return images
    except Exception as e:
        logger.error(f"Error scanning folder: {str(e)}")
        raise

def get_position_offset(image_size, element_size, position):
    # """Calculate element position based on anchor point"""
    width, height = image_size
    elem_width, elem_height = element_size
    
    positions = {
        'top-left': (10, 10),
        'top-right': (width - elem_width - 10, 10),
        'center': ((width - elem_width) // 2, (height - elem_height) // 2),
        'bottom-left': (10, height - elem_height - 10),
        'bottom-right': (width - elem_width - 10, height - elem_height - 10),
    }
    return positions.get(position, positions['bottom-right'])

def apply_image_watermark(input_path, watermark_path, output_path, position='bottom-right', opacity=100):
    # """Apply PNG watermark to image"""
    try:
        base_image = Image.open(input_path).convert('RGBA')
        watermark = Image.open(watermark_path).convert('RGBA')
        
        logger.debug(f"Loaded image {input_path} and watermark {watermark_path}")
        
        alpha = watermark.split()[3]
        alpha = alpha.point(lambda p: int(p * (opacity / 100)))
        watermark.putalpha(alpha)
        
        pos = get_position_offset(base_image.size, watermark.size, position)
        logger.debug(f"Watermark position: {pos} on image {base_image.size}")
        
        base_image.paste(watermark, pos, watermark)
        
        # Save in original format
        file_extension = os.path.splitext(input_path)[1].lower()
        if file_extension in {'.jpg', '.jpeg'}:
            if base_image.mode == 'RGBA':
                output_image = Image.new('RGB', base_image.size, (255, 255, 255))
                output_image.paste(base_image, mask=base_image.split()[3])
            else:
                output_image = base_image.convert('RGB')
            output_image.save(output_path, 'JPEG', quality=95)
        elif file_extension == '.png':
            base_image.save(output_path, 'PNG')
        elif file_extension == '.webp':
            base_image.save(output_path, 'WEBP')
        elif file_extension == '.gif':
            base_image.save(output_path, 'GIF')
        else:
            base_image.save(output_path, 'PNG')
        
        logger.info(f"Applied image watermark: {input_path} -> {output_path}")
        return True
    except Exception as e:
        logger.error(f"Error applying image watermark to {input_path}: {str(e)}")
        raise

def batch_watermark_images(input_folder, watermark_path, output_folder, position='bottom-right', opacity=100):
    # """Apply watermark to all images in folder"""
    images = get_image_files(input_folder)
    logger.info(f"Starting batch watermark: {len(images)} images with {watermark_path}")
    
    processed = 0
    for idx, image_path in enumerate(images):
        try:
            file_extension = os.path.splitext(image_path)[1].lower()
            filename = os.path.splitext(os.path.basename(image_path))[0] + file_extension
            output_path = os.path.join(output_folder, filename)
            apply_image_watermark(image_path, watermark_path, output_path, position, opacity)
            processed += 1
            yield {"current": processed, "total": len(images), "skipped": 0}
        except Exception as e:
            logger.error(f"Error watermarking {os.path.basename(image_path)}: {str(e)}")
            continue

def apply_text_watermark(input_path, output_path, text, position='bottom-right', font_size=50, opacity=80, color='#ffffff'):
    # """Apply text watermark to image"""
    try:
        image = Image.open(input_path).convert('RGBA')
        logger.debug(f"Loaded image {input_path} for text watermark")
        
        # Create text layer
        txt_layer = Image.new('RGBA', image.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(txt_layer)
        
        # Parse color
        if color.startswith('#'):
            color_rgb = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
            color = color_rgb + (int(255 * opacity / 100),)
        else:
            color = (255, 255, 255, int(255 * opacity / 100))
        
        font = None
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                font = ImageFont.load_default()
        
        logger.debug(f"Using font with size {font_size}")
        
        bbox = draw.textbbox((0, 0), text, font=font)
        text_size = (bbox[2] - bbox[0], bbox[3] - bbox[1])
        pos = get_position_offset(image.size, text_size, position)
        logger.debug(f"Text position: {pos}, size: {text_size}")
        
        draw.text(pos, text, font=font, fill=color)
        
        image = Image.alpha_composite(image, txt_layer)
        
        # Save in original format
        file_extension = os.path.splitext(input_path)[1].lower()
        if file_extension in {'.jpg', '.jpeg'}:
            if image.mode == 'RGBA':
                output_image = Image.new('RGB', image.size, (255, 255, 255))
                output_image.paste(image, mask=image.split()[3])
            else:
                output_image = image.convert('RGB')
            output_image.save(output_path, 'JPEG', quality=95)
        elif file_extension == '.png':
            image.save(output_path, 'PNG')
        elif file_extension == '.webp':
            image.save(output_path, 'WEBP')
        elif file_extension == '.gif':
            image.save(output_path, 'GIF')
        else:
            image.save(output_path, 'PNG')
        
        logger.info(f"Applied text watermark: {input_path} -> {output_path}")
        return True
    except Exception as e:
        logger.error(f"Error applying text watermark to {input_path}: {str(e)}")
        raise

def batch_text_watermark_images(input_folder, output_folder, text, position='bottom-right', font_size=50, opacity=80, color='#ffffff'):
    # """Apply text watermark to all images in folder"""
    images = get_image_files(input_folder)
    logger.info(f"Starting batch text watermark: {len(images)} images with text '{text}'")
    
    processed = 0
    for idx, image_path in enumerate(images):
        try:
            file_extension = os.path.splitext(image_path)[1].lower()
            filename = os.path.splitext(os.path.basename(image_path))[0] + file_extension
            output_path = os.path.join(output_folder, filename)
            apply_text_watermark(image_path, output_path, text, position, font_size, opacity, color)
            processed += 1
            yield {"current": processed, "total": len(images), "skipped": 0}
        except Exception as e:
            logger.error(f"Error text watermarking {os.path.basename(image_path)}: {str(e)}")
            continue

def resize_image(input_path, output_path, width, height, maintain_aspect=True):
    # """Resize a single image"""
    try:
        image = Image.open(input_path)
        original_width, original_height = image.size
        
        logger.debug(f"Resizing {os.path.basename(input_path)}: {original_width}x{original_height} to {width}x{height}")
        
        if maintain_aspect:
            aspect_ratio = original_width / original_height
            target_aspect = width / height
            
            if aspect_ratio > target_aspect:
                new_height = height
                new_width = int(height * aspect_ratio)
            else:
                new_width = width
                new_height = int(width / aspect_ratio)
        else:
            new_width, new_height = width, height
        
        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Save in original format
        file_extension = os.path.splitext(input_path)[1].lower()
        if file_extension in {'.jpg', '.jpeg'}:
            if image.mode == 'RGBA':
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[3])
                image = background
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            image.save(output_path, 'JPEG', quality=95)
        elif file_extension == '.png':
            image.save(output_path, 'PNG')
        elif file_extension == '.webp':
            image.save(output_path, 'WEBP')
        elif file_extension == '.gif':
            image.save(output_path, 'GIF')
        else:
            image.save(output_path, 'PNG')
        logger.info(f"Resized: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")
        return True
    except Exception as e:
        logger.error(f"Error resizing {input_path}: {str(e)}")
        raise

def bulk_resize_images(input_folder, output_folder, width, height, maintain_aspect=True):
    # """Resize all images in folder"""
    images = get_image_files(input_folder)
    logger.info(f"Starting bulk resize: {len(images)} images to {width}x{height}")
    
    skipped = 0
    processed = 0
    
    for idx, image_path in enumerate(images):
        try:
            image = Image.open(image_path)
            original_width, original_height = image.size
            
            if original_width < width or original_height < height:
                logger.warning(f"Skipping {os.path.basename(image_path)}: {original_width}x{original_height} < {width}x{height}")
                skipped += 1
                continue
            
            if maintain_aspect:
                aspect_ratio = original_width / original_height
                target_aspect = width / height
                
                if aspect_ratio > target_aspect:
                    new_height = height
                    new_width = int(height * aspect_ratio)
                else:
                    new_width = width
                    new_height = int(width / aspect_ratio)
            else:
                new_width, new_height = width, height
            
            logger.debug(f"Resizing {os.path.basename(image_path)}: {original_width}x{original_height} -> {new_width}x{new_height}")
            
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            file_extension = os.path.splitext(image_path)[1].lower()
            filename = os.path.splitext(os.path.basename(image_path))[0] + file_extension
            output_path = os.path.join(output_folder, filename)
            
            if file_extension in {'.jpg', '.jpeg'}:
                if image.mode == 'RGBA':
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[3])
                    image = background
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                image.save(output_path, 'JPEG', quality=95)
            elif file_extension == '.png':
                image.save(output_path, 'PNG')
            elif file_extension == '.webp':
                image.save(output_path, 'WEBP')
            elif file_extension == '.gif':
                image.save(output_path, 'GIF')
            else:
                image.save(output_path, 'PNG')
            
            processed += 1
            logger.info(f"Resized: {os.path.basename(image_path)} -> {filename}")
            
            yield {"current": processed, "total": len(images), "skipped": skipped}
        except Exception as e:
            logger.error(f"Error resizing {os.path.basename(image_path)}: {str(e)}")
            continue

def bulk_crop_images(input_folder, output_folder, crop_width, crop_height, crop_type='center'):
    # """Crop all images in folder"""
    images = get_image_files(input_folder)
    logger.info(f"Starting bulk crop: {len(images)} images to {crop_width}x{crop_height}")
    
    skipped = 0
    processed = 0
    
    for idx, image_path in enumerate(images):
        try:
            image = Image.open(image_path)
            original_width, original_height = image.size
            
            if original_width < crop_width or original_height < crop_height:
                logger.warning(f"Skipping {os.path.basename(image_path)}: {original_width}x{original_height} < {crop_width}x{crop_height}")
                skipped += 1
                continue
            
            if crop_type == 'center':
                left = (original_width - crop_width) // 2
                top = (original_height - crop_height) // 2
            else:  
                left = max(0, (original_width - crop_width) // 4)
                top = max(0, (original_height - crop_height) // 4)
            
            right = left + crop_width
            bottom = top + crop_height
            
            logger.debug(f"Cropping {os.path.basename(image_path)}: box=({left}, {top}, {right}, {bottom})")
            
            image = image.crop((left, top, right, bottom))
            
            file_extension = os.path.splitext(image_path)[1].lower()
            filename = os.path.splitext(os.path.basename(image_path))[0] + file_extension
            output_path = os.path.join(output_folder, filename)
            
            if file_extension in {'.jpg', '.jpeg'}:
                if image.mode == 'RGBA':
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[3])
                    image = background
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                image.save(output_path, 'JPEG', quality=95)
            elif file_extension == '.png':
                image.save(output_path, 'PNG')
            elif file_extension == '.webp':
                image.save(output_path, 'WEBP')
            elif file_extension == '.gif':
                image.save(output_path, 'GIF')
            else:
                image.save(output_path, 'PNG')
            
            processed += 1
            logger.info(f"Cropped: {os.path.basename(image_path)} -> {filename}")
            
            yield {"current": processed, "total": len(images), "skipped": skipped}
        except Exception as e:
            logger.error(f"Error cropping {os.path.basename(image_path)}: {str(e)}")
            continue
