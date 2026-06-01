from docx import Document


def replace_paragraph_text(doc, old, new):
    for p in doc.paragraphs:
        if old in p.text:
            # rebuild runs to preserve basic formatting as much as possible
            for r in p.runs:
                r.text = ''
            p.add_run(p.text.replace(old, new))


def replace_contains(doc, contains, new_text_full):
    for p in doc.paragraphs:
        if contains in p.text:
            for r in p.runs:
                r.text = ''
            p.add_run(new_text_full)


def main():
    title = '2PC with Presumed Abort (PA): “E-Commerce Checkout”'

    # Update proposal
    prop = Document('Proposal_2pages.docx')
    replace_contains(prop, 'Project Title:', f'Project Title: {title}')
    replace_contains(prop, 'Project Category/ID:', 'Project Category/ID: #32: 2PC with Presumed Abort (PA)')
    prop.save('Proposal_2pages.docx')

    # Update analysis
    ana = Document('The_Analysis_Ozsu_Valduriez.docx')
    # subtitle line
    replace_contains(ana, 'Project: Two-Phase Commit (2PC) with Presumed Abort for an E-commerce Order Workflow', f'Project: {title}')
    ana.save('The_Analysis_Ozsu_Valduriez.docx')

    print('Updated titles in both DOCX files')


if __name__ == '__main__':
    main()
