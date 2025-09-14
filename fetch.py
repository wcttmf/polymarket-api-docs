import os, shutil, requests, bs4

doc_dir = './docs'

# os.makedirs(doc_dir, exist_ok=True)
# shutil.rmtree(doc_dir)
# os.makedirs(doc_dir, exist_ok=True)

soup = bs4.BeautifulSoup(requests.get('https://docs.polymarket.com/quickstart/introduction/main').content, 'lxml')

for script in soup.select('script'):
    if '\\"docsConfig\\"' in script.get_text():
        text = script.get_text().rstrip().lstrip()
        assert text.startswith('self.__next_f.push(')
        text = text.removeprefix('self.__next_f.push(')
        assert text.endswith(')')
        text = text.removesuffix(')')
        import json
        text = json.loads(text)[1]
        text = text[text.find(':') + 1:]
        def get_docs_config(data):
            if isinstance(data, list):
                for inner in data:
                    if result := get_docs_config(inner):
                        return result
            if isinstance(data, dict):
                if 'docsConfig' in data:
                    return data['docsConfig']
                for inner_key in data:
                    if result := get_docs_config(data[inner_key]):
                        return result
        docs_config = get_docs_config(json.loads(text))
        assert docs_config
        break
else:
    raise Exception('docsConfig not found')

def iter_page_path(page):
    if isinstance(page, str):
        yield page
    if isinstance(page, dict):
        for item in page.get('groups', []):
            yield from iter_page_path(item)
        for item in page.get('pages', []):
            yield from iter_page_path(item)
    if isinstance(page, list):
        for item in page:
            yield from iter_page_path(item)

def remove_attrs(e):
    for tag in e.descendants:
        if hasattr(tag, 'attrs'):
            tag.attrs = {}

import time
for path in iter_page_path(docs_config['navigation']['tabs']):
    url = f'https://docs.polymarket.com/{path}'
    fpath = f'{doc_dir}/{path}.html'
    if os.path.exists(fpath):
        print(f'skipping {url}')
        continue
    print(f'fetching {url}')
    soup = bs4.BeautifulSoup(requests.get(url).content, 'lxml')
    if e := soup.select_one('#content-area'):
        os.makedirs(os.path.dirname(fpath), exist_ok=True)
        with open(fpath, 'w') as fp:
            if side := soup.select_one('#content-side-layout'):
                remove_attrs(side)
                fp.write(str(side))
            remove_attrs(e)
            fp.write(str(e))
    time.sleep(3)
