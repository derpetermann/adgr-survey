#!/usr/bin/env python3
"""
CSV to SpeechRecorder XML Converter
-------------------------------------
Converts a survey in xlsx format into a valid SpeechRecorder XML script,
matching the structure of SpeechRecPrompts_4.dtd as used in SpeechRecorder v4+.


Usage:
    python survey_to_speechrecorder.py input.csv output.xml sutsilvan
"""

import argparse
from os import mkdir
from pathlib import Path

import os
import pandas as pd

import xml.etree.ElementTree as ET

from openpyxl.styles.builtins import output

from schema import get_schema, Section

IMG_TYPES = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.gif': 'image/gif'
}

# survey_id: idiom
# force specific code type for all?

def read_survey_section(file_path: Path | str, section: Section) -> pd.DataFrame:
    """Read a section of the survey from an xlsx file and verify it against its expected schema.

    Args:
        file_path: Path to the xlsx file.
        section:   Section enum value identifying the sheet to read and validate.

    Returns:
        DataFrame containing the prompts and metadata from the specified sheet.
    """
    survey_section = pd.read_excel(
        file_path,
        sheet_name=section.value,
        dtype={"code": str},
        dtype_backend="numpy_nullable"
    )
    return get_schema(section).validate(survey_section)


def write_speechrecorder_xml(script: ET.ElementTree, output_path: Path, ) -> None:
    """Write the SpeechRecorder recording script to an XML file.

    Includes the XML declaration and DOCTYPE reference required by SpeechRecorder.

    Args:
        script: ElementTree representing the recording script.
        output_path: Path to the output XML file.
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
        f.write('<!DOCTYPE script SYSTEM "SpeechRecPrompts_4.dtd">\n')
        script.write(f, encoding='unicode', xml_declaration=False)


def to_speechrecorder_xml(
        path_xlsx: Path | str,
        speechrecorder_folder: Path | str,
        idiom: str,
        copy_images: bool = True,
) -> None:
    """
    Convert a survey from an xlsx file to a SpeechRecorder XML script.

    Args:
        path_xlsx: Path to the input xlsx file.
        speechrecorder_folder: Path to the folder where SpeechRecorder expects
            its project folders. The XML file will be written to
            speechrecorder_folder / idiom.
        idiom: Language idiom identifier, used as the script ID and as the
            project folder name in SpeechRecorder.
        copy_images: Whether to copy the prompt images to speechrecorder_folder/images

    Returns:
        None. Writes the XML script to speechrecorder_folder / {idiom} / {idiom}_script.xml.

    Raises:
        NotImplementedError: If the schema for the given section is not yet implemented.
        pa.errors.SchemaError: If the xlsx data fails validation.
    """

    path_xlsx = Path(path_xlsx)
    speechrecorder_folder = Path(speechrecorder_folder)

    # Read and validate the survey section
    section = Section.FRAGEBUCH
    survey_section = read_survey_section(path_xlsx, section)

    # Build SpeechRecorder XML tree
    root = ET.Element('script', id=f"survey_{idiom}")
    recording_script_node = ET.SubElement(root, 'recordingscript')
    section_node = ET.SubElement(
        recording_script_node,
        'section',
        name=section.value.lower(),
        order='sequential'
    )

    for _, row in survey_section.iterrows():
        code = row["code"].strip()
        prompt = row[f"prompt_{idiom}"].strip()
        image = row["prompt_image"].strip() if pd.notna(row["prompt_image"]) else ""
        prompt_type = row["prompt_type"].strip().lower()

        recording_node = ET.SubElement(section_node, 'recording', itemcode=code)
        prompt_node    = ET.SubElement(recording_node, 'recprompt')

        if prompt_type == 'image':
            ext = os.path.splitext(image)[1].lower()
            image_type = IMG_TYPES.get(ext)
            if not image_type:
                print(f"Warning: unrecognised file extension '{ext}' "
                      f"for item '{code}' — mimetype will be omitted")
                ET.SubElement(prompt_node, 'mediaitem', src=f"images/{image}")
            else:
                ET.SubElement(prompt_node, 'mediaitem', mimetype=image_type, src=f"images/{image}")

        elif prompt_type == 'text':
            media_item_node = ET.SubElement(prompt_node, 'mediaitem')
            media_item_node.text = prompt

        elif prompt_type == 'image+text':
            img_path = (Path(speechrecorder_folder) / idiom / "images" / image).as_uri()
            html_content = (
                f"<html><body>"
                f'<img src="{img_path}"/>'
                f"<p>{prompt}</p>"
                f"</body></html>")
            media_item_node = ET.SubElement(prompt_node, 'mediaitem', mimetype='text/html')
            media_item_node.text = html_content

    # Pretty-print and write to file (Python 3.9+)
    ET.indent(root, space='  ')
    output_folder = speechrecorder_folder / idiom

    Path(output_folder).mkdir(parents=True, exist_ok=True)
    Path(output_folder/"images").mkdir(parents=True, exist_ok=True)
    write_speechrecorder_xml(ET.ElementTree(root), output_folder/f"{idiom}_script.xml")

    if copy_images:
        """To be implemented."""
        pass


    print(f"SpeechRecorder script written to: {output_folder}")
    print(f"Script ID:    'survey_{idiom}'")
    print(f"Total items:  {len(survey_section)}")


def main():
    parser = argparse.ArgumentParser(
        description='Convert a survey in xlsx format to a SpeechRecorder XML script.'
    )
    parser.add_argument('path_xlsx',  help='Path to input survey xlsx file')
    parser.add_argument('speechrecorder_folder',
                        help='Path to folder where SpeechRecorder expects its project folders')
    parser.add_argument('idiom',
                        help='Language idiom identifier used as the script ID and project folder name')
    args = parser.parse_args()

    to_speechrecorder_xml(args.path_xlsx, args.speechrecorder_folder,
                          args.idiom)


if __name__ == '__main__':
    main()


# todo: copy images, iterate over different sections, style and format html

