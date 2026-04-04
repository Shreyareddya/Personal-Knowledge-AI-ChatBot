from sqlalchemy.orm import Session
from app.models.catalog import Document, Folder
import random

def get_knowledge_graph_data(user_id: int, db: Session):
    """
    Constructs a semantic graph mapping the relationship between:
    Folders (Hubs) -> Subjects (Clusters) -> Documents (Nodes)
    """
    folders = db.query(Folder).filter(Folder.user_id == user_id).all()
    documents = db.query(Document).filter(Document.user_id == user_id).all()

    nodes = []
    links = []
    
    # 1. Add User Root Node
    nodes.append({"id": "Root", "label": "Personal Hub", "type": "root", "val": 30})

    # 2. Add Folders
    for f in folders:
        folder_node_id = f"folder_{f.id}"
        nodes.append({"id": folder_node_id, "label": f.name, "type": "folder", "val": 20})
        links.append({"source": "Root", "target": folder_node_id})

        # 3. Add Subjects within this folder (derived from documents)
        folder_docs = [d for d in documents if d.folder_id == f.id]
        subjects = list(set([d.subject for d in folder_docs if d.subject]))
        
        for s in subjects:
            subject_node_id = f"subject_{f.id}_{s}"
            nodes.append({"id": subject_node_id, "label": s, "type": "subject", "val": 15})
            links.append({"source": folder_node_id, "target": subject_node_id})

            # 4. Add Documents
            subject_docs = [d for d in folder_docs if d.subject == s]
            for d in subject_docs:
                doc_node_id = f"doc_{d.id}"
                nodes.append({"id": doc_node_id, "label": d.name, "type": "document", "val": 10})
                links.append({"source": subject_node_id, "target": doc_node_id})

    return {"nodes": nodes, "links": links}
