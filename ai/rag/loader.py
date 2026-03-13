import os


def load_repo_files(repo_path):

    documents = []

    for root, dirs, files in os.walk(repo_path):
        for file in files:

            if file.endswith((".py", ".md", ".txt", ".js", ".html", ".css")):

                path = os.path.join(root, file)

                try:
                    with open(path, "r", encoding="utf-8") as f:
                        documents.append(
                            {
                                "path": path,
                                "content": f.read()
                            }
                        )
                except:
                    pass

    return documents