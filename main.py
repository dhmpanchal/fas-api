from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from database import engine, Base, SessionLocal
from sqlalchemy.orm import Session
from models import Blog, User
from schemas import BlogCreate, BlogResponse, UserCreate, UserResponse, UserLogin
from utils import hash_password, verify_password
from auth import create_access_token, get_current_user

Base.metadata.create_all(bind=engine)

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Define a simple route to test the API
@app.get("/")
def read_root():
    return {"message": "Welcome to the Blog API!"}

# User registration and login routes
@app.post("/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    # Check if the user already exists
    existing_user = db.query(User).filter(User.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    # Create the new user
    db_user = User(username=user.username, email=user.email, hashed_password=hash_password(user.password))
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# User login route
@app.post("/login")
def login_user(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.username == form_data.username).first()
    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    access_token = create_access_token(data={"id": db_user.id})
    return {"access_token": access_token, "token_type": "bearer"}

# Blog CRUD operations
# Create a new blog post
@app.post("/blog", response_model=BlogResponse)
def create_blog(blog: BlogCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_blog = Blog(title=blog.title, content=blog.content)
    db.add(db_blog)
    db.commit()
    db.refresh(db_blog)
    return db_blog

# Get all blog posts
@app.get("/blogs")
def get_blogs(page: int = 1, page_size: int = 5, search: str = None, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    query = db.query(Blog)
    if search:
        query = query.filter(Blog.title.contains(search))
    total_blogs = query.count()
    blogs = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total_blogs,
        "page": page,
        "page_size": page_size,
        "blogs": blogs
    }

# Get a single blog post by ID
@app.get("/blog/{blog_id}", response_model=BlogResponse)
def get_blog(blog_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    return blog

# Update a blog post by ID
@app.put("/blog/{blog_id}", response_model=BlogResponse)
def update_blog(blog_id: int, blog: BlogCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not db_blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    db_blog.title = blog.title
    db_blog.content = blog.content
    db.commit()
    db.refresh(db_blog)
    return db_blog

# Delete a blog post by ID
@app.delete("/blog/{blog_id}")
def delete_blog(blog_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not db_blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    db.delete(db_blog)
    db.commit()
    return {"message": "Blog deleted successfully"}