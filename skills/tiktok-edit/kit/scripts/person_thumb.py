"""Khung thumbnail có động tác tay lấy từ clip quay gốc: màu studio, tách nền, đặt lên nền giấy có thẻ series. person_thumb.py <clip> <khung> <phóng> <dời x>"""
import sys; sys.path[:0]=["scripts"]
import cv2,numpy as np,compose,studio
from media import faces
v,n,s,dx=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
bg=cv2.imread("assets/backgrounds/series_paper.png"); c=cv2.VideoCapture(v); c.set(1,n); im=c.read()[1]; m=compose.Masker(f"thumb|{v}|{n}").get(0,im); f=faces(im[...,::-1])[0]
g=studio.grade(im,m,f[:2],studio.ref(studio.takes(v),n/c.get(5))); cx=f[0]*im.shape[1]; M=cv2.resize(m,(im.shape[1],im.shape[0])); hy=np.where((M[:,int(cx)-60:int(cx)+60]>128).any(1))[0][0]
compose.person(bg,g,m,s,540+dx-cx*s,930-hy*s); cv2.imwrite("workspace/thumb_frame.png",bg)
