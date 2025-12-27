# -*- coding: utf-8 -*-
"""
Created on Thu Jul 31 18:49:59 2025

@author: Alain
"""

import cartopy.io.shapereader as shpreader
import matplotlib.pyplot as plt
from shapely import affinity
import numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon,LineString,GeometryCollection
from shapely.ops import split



anglex=-40 #angle de rotation terre de base E0
           # autour de l'axe x longitude 0 et latitude 0 pour obtenir la terre
           #E1
anglez=7.5 #ensuite on tourne E1 de cet angle autour de ses pôles pour obtenir
           #E2 qui est la terre finale

def save_map(fig, filename='map.png', dpi=600):
    """
    Sauvegarder la carte dans un fichier

    Args:
        fig: objet figure Matplotlib
        filename: nom du fichier
        dpi: résolution de l'image
    """
    fig.savefig(filename, dpi=dpi, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    print(f"Carte sauvegardée dans {filename}")


def visualize_multipolygon(ax, multipolygon, country_name, seuil, figsize=(12, 8), alpha_line=0):
    """
    Visualize a Shapely MultiPolygon using matplotlib.

    Parameters:
    -----------
    ax : matplotlib.axes.Axes
        Axes to plot on
    multipolygon : MultiPolygon
        Shapely MultiPolygon to visualize
    country_name : str
        Name for the title
    figsize : tuple
        Figure size (width, height)
    """
    for i, polygon in enumerate(multipolygon.geoms):
        # Plot exterior
        bounds = polygon.bounds
        minx, miny, maxx, maxy = bounds
        dx=np.abs(maxx-minx)
        dy=np.abs(maxy-miny)

        #on ne visualise pas les polygones trops petits
        if dx>=seuil or dy>=seuil:

            x, y = polygon.exterior.xy
            ax.plot(x, y, color="black", linewidth=.5, alpha=alpha_line)
            ax.fill(x, y, alpha=1, color='LightGray')

            # Plot holes
            for hole in polygon.interiors:
                hx, hy = hole.xy
                ax.fill(hx, hy, alpha=1.0,color="LightBlue")


    return None


def extract_country_multipolygon(country_name, resolution='10m'):
    """
    Extract country geometry from Cartopy Natural Earth data at specified resolution
    and convert to Shapely MultiPolygon.

    Parameters:
    -----------
    country_name : str
        Name of the country to extract
    resolution : str
        Resolution of the data ('110m', '50m', or '10m')

    Returns:
    --------
    MultiPolygon or None
        Shapely MultiPolygon object containing country boundaries
    """

    countries_shp = shpreader.natural_earth(
        resolution='10m',
        category='cultural',
        name='admin_0_countries'
     )

    # Search through all countries
    for country in shpreader.Reader(countries_shp).records():
        # Check if this is the country we want
        if country.attributes.get('NAME', '').lower() == country_name.lower():
            # Convert to Shapely geometry
            geom = shape(country.geometry)

            # Ensure it's a MultiPolygon
            if isinstance(geom, Polygon):
                multipolygon = MultiPolygon([geom])
            elif isinstance(geom, MultiPolygon):
                multipolygon = geom
            else:
                return None
            return multipolygon

    return None

def put_marker(ax,lon,lat,shape,text,color,label=None):
    #put marker with a test on the map

    lon1,lat1=rotate(lon,lat,anglex,anglez)
    ax.plot(lon1,lat1,shape,color=color,markersize=8,label=label,alpha=0.5)
    ax.text(lon1,lat1,text,ha='center',va='center',color='w',fontsize=6,\
             alpha=1,weight='bold')
    return

def split_line(lons,lats,eps):
    #split coastlines to avoid lines joining 2 distant points
    lines_lon=[]
    lines_lat=[]
    llon=[lons[0]]
    llat=[lats[0]]
    interrupt=0
    for i in range(1,len(lons)):
        dlon=lons[i]-lons[i-1]
        dlat=lats[i]-lats[i-1]
        if np.abs(dlon)<eps and np.abs(dlat)<eps:
            llon.append(lons[i])
            llat.append(lats[i])
        else:
            interrupt=1
            lines_lon.append(llon)
            lines_lat.append(llat)
            llon=[lons[i]]
            llat=[lats[i]]
    if interrupt==0:
        lines_lon.append(llon)
        lines_lat.append(llat)

    return lines_lon, lines_lat

def rotate(lon,lat,anglex,anglez):
    #rotation with longitude discontinuity
    ax=np.radians(anglex)
    az=np.radians(anglez)
    lamb=np.radians(lat)
    L=np.radians(lon)


    x=np.cos(lamb)*np.cos(L)
    y=np.cos(lamb)*np.sin(L)
    z=np.sin(lamb)

    x1=x
    y1=y*np.cos(ax)-z*np.sin(ax)
    z1=y*np.sin(ax)+z*np.cos(ax)

    x2=x1*np.cos(az)+y1*np.sin(az)
    y2=y1*np.cos(az)-x1*np.sin(az)
    z2=z1

    theta=np.arcsin(z2)
    psi=np.arctan2(y2,x2)

    return np.degrees(psi),np.degrees(theta)

def unwrapped_rotate(lons,lats,anglex,anglez):
    #rotation with continuity maintained(useful to split polygons)
    ax=np.radians(anglex)
    az=np.radians(anglez)

    lons1=[]
    lats1=[]
    for i in range(len(lons)):
        lamb=np.radians(lats[i])
        L=np.radians(lons[i])


        x=np.cos(lamb)*np.cos(L)
        y=np.cos(lamb)*np.sin(L)
        z=np.sin(lamb)

        x1=x
        y1=y*np.cos(ax)-z*np.sin(ax)
        z1=y*np.sin(ax)+z*np.cos(ax)

        x2=x1*np.cos(az)+y1*np.sin(az)
        y2=y1*np.cos(az)-x1*np.sin(az)
        z2=z1

        theta=np.arcsin(z2)
        psi=np.arctan2(y2,x2)
        if i>=1:
           if np.degrees(psi)-lons1[i-1]>=180:
               psi=psi-2*np.pi
           if np.degrees(psi)-lons1[i-1]<=-180:
               psi=psi+2*np.pi

        lons1.append(np.degrees(psi))
        lats1.append(np.degrees(theta))

    return lons1, lats1

def smooth(lons,lats,thresh):
    #smooth coastline irregularities on the map
    lons1=[lons[0]]
    lats1=[lats[0]]
    n=len(lons)
    for i in range(n-1):
        dx=lons[i+1]-lons[i]
        dy=lats[i+1]-lats[i]
        if dx**2+dy**2>thresh**2:
            lons1.append(lons[i+1])
            lats1.append(lats[i+1])
    return lons1,lats1

def check_size(lons,lats,seuil):
    #check the size of a line part of coastline
    max_x=np.max(lons)
    min_x=np.min(lons)
    max_y=np.max(lats)
    min_y=np.min(lats)
    dx=np.abs(max_x-min_x)
    dy=np.abs(max_y-min_y)
    if dx<seuil and dy<seuil:
        ck=0
    else:
        ck=1
    return ck


def rotate_multipolygon(multipolygon):
    polys=[]
    for i, polygon in enumerate(multipolygon.geoms):
        # Plot exterior
        sx, sy = polygon.exterior.xy
        sx1,sy1=unwrapped_rotate(sx,sy,anglex,anglez)

        # Plot holes
        #for hole in polygon.interiors:
        #    hx, hy = hole.xy
        #    hx1,hy1=unwrapped_rotate(hx,hy,anglex,anglez)
        exter=list(zip(sx1,sy1))
        #inter=list(zip(hx1,hy1))
        #inter=[]

        #pol=Polygon(exter,[inter])
        pol=Polygon(exter)
        polseq1=process_polygon1([pol]) #process parts with longitude > 180°
        polseq2=process_polygon2(polseq1) #process parts with longitude <-180°
        for p in polseq2:
            polys.append(p)

    rot_multipoly=MultiPolygon(polys)
    return rot_multipoly

def process_polygon1(polyseq):
    #process parts with longitude > 180°

    poly=polyseq[0]
    result=[]

    for poly in polyseq:

        xmin,ymin,xmax,ymax=poly.bounds

        if xmax>180:
            cutting_line = LineString([(180,-90), (180, 90)])
            res = split(poly, cutting_line)
            res1 = [g for g in res.geoms if g.geom_type == 'Polygon']
            for p in res1:
                xxmin,yymin,xxmax,yymax=p.bounds
                if xxmax>180:
                    result.append(affinity.translate(p,-360,0))
                else:
                    result.append(p)
        else:
            result.append(poly)

    return result

def process_polygon2(polyseq):
    #process parts with longitude <-180°

    result=[]

    for poly in polyseq:
        xmin,ymin,xmax,ymax=poly.bounds

        if xmin<-180:
            cutting_line = LineString([(-180,-90), (-180, 90)])
            res = split(poly, cutting_line)
            res1 = [g for g in res.geoms if g.geom_type == 'Polygon']
            for p in res1:
                xxmin,yymin,xxmax,yymax=p.bounds
                if xxmin<-180:
                    result.append(affinity.translate(p,360,0))
                else:
                    result.append(p)
        else:
            result.append(poly)

    return result

def get_all_country_names():
    """
    Récupère la liste de tous les noms de pays
    """
    countries_shp = shpreader.natural_earth(
        resolution='110m',
        category='cultural',
        name='admin_0_countries'
    )

    country_names = []
    for country in shpreader.Reader(countries_shp).records():
        country_names.append(country.attributes['NAME'])

    return sorted(country_names)





# Function to read and parse the text file of coastlines
def read_feature_file(file_path):
    features = []  # List of lines or multilines (each is a list of (lon, lat))
    with open(file_path, 'r') as f:
        current_line = []
        for line in f:
            line = line.strip()
            if line in ('LINE', 'MULTILINE'):
                if current_line:
                    features.append(current_line)
                    current_line = []
            else:
                lon, lat = map(float, line.split(','))
                current_line.append((lon, lat))
        if current_line:
            features.append(current_line)
    return features




# MAIN

if __name__ == "__main__":



    plt.close("all")

    # File path to the text file
    file_path = 'high_res_coastline.txt'

    # Read features
    features = read_feature_file(file_path)
    rot_features=[]
    for line in features:
        rot_line=[]
        lons, lats = zip(*line)
        lons1=[]
        lats1=[]
        for i in range(len(lons)):
            psi,theta=rotate(lons[i],lats[i],anglex,anglez)
            lons1.append(psi)
            lats1.append(theta)
            rot_line.append((lons1[i],lats1[i]))
        rot_features.append(rot_line)

    #longitude discontinuity processing
    iseq=[]
    jseq=[]
    for i in range(len(rot_features)):
        rot_line=rot_features[i]
        lons,lats=zip(*rot_line)
        for j in range(1,len(lons)):
            dlon=lons[j]-lons[j-1]
            dlat=lats[j]-lats[j-1]
            if np.abs(dlon)>90:
                iseq.append(i)
                jseq.append(j)

    coupures_dic={}
    for i in range(len(iseq)):
        k=iseq[i]
        coupures_dic[k]=list([])

    for i in range(len(iseq)):
        k=iseq[i]
        ll=coupures_dic[k].copy()
        ll.append(jseq[i])
        coupures_dic[k]=ll.copy()


    rot_features1=[]
    for i in range(len(rot_features)):
        rot_line=rot_features[i]
        if not(i in iseq):
            rot_features1.append(rot_line)
        else:
            for k in coupures_dic.keys():
                if i==k:
                    cuts=coupures_dic[k]
                    cuts.append(len(rot_line))
                    cuts.insert(0,0)
                    rline1=np.array(rot_line)
                    for j in range(1,len(cuts)):
                        rot_line2=list(rline1[cuts[j-1]:cuts[j]])
                    rot_features1.append(rot_line2)



    #visualisation des polygones des pays
    cnames=get_all_country_names()
    fig, ax = plt.subplots(figsize=(12, 8))

    ax.set_facecolor('lightblue')

    for name in cnames:
        multipolygon=extract_country_multipolygon(name, resolution='10m')
        multi=rotate_multipolygon(multipolygon)
        visualize_multipolygon(ax, multi,name,1.5, figsize=(12, 8))

    #rotated coastline visu
    for rot_line in rot_features1:
        lons, lats = zip(*rot_line)

        lines_lon,lines_lat=split_line(lons,lats,3)

        lines_lon1=[]
        lines_lat1=[]
        for i in range(len(lines_lon)):
            lons2,lats2=smooth(lines_lon[i],lines_lat[i],0.05*0)
            lines_lon1.append(lons2)
            lines_lat1.append(lats2)


        for i in range(len(lines_lon1)):
            if check_size(lines_lon1[i],lines_lat1[i], 1.5)==1:
                ax.plot(lines_lon1[i], lines_lat1[i],linewidth=.5,color='k')

    #La dent
    multipolygon=extract_country_multipolygon('New Zealand', resolution='110m')
    pol=multipolygon.geoms[18]
    pol=affinity.rotate(pol,270,'center')
    pol=affinity.translate(pol,-325,35)
    pol=affinity.scale(pol,3,5)
    multi= MultiPolygon([pol])
    visualize_multipolygon(ax, multi, 'Tooth',1.5, figsize=(12, 8),alpha_line=1)

    #placement machines
    lons = [30,15,75,100,130,100,5,15,-128,-71]
    lats = [-32,15,30,35,-32,65,52,65,52,-18]
    txt=['','','1','','','','1','','','']
    put_marker(ax, lons[0],lats[0],'D',txt[0],'k','Machines')
    for k in range(1,len(lons)):
        put_marker(ax, lons[k],lats[k],'D',txt[k],'k')

    #placement cités
    lons=[127,-85,-60,-83,-57,-36,-45,-63,15,13,15,-4,-6,6,0,3,2,71,90,96,102,111,
          116,124,143,139,147,170,176]
    lats=[38,27,45,58,11,5,-28,-49,-32,36,43,45,48,42,50.25,52,55,17,20,8,9,16,-6,
          37,57,-12,-40,-37,-42]
    txts=['4','6','5','4','3','2','3','4','6','6','3','1','3','2','3','2','3','5',
          '2','4','4','4','5','4','5','6','4','3','3']

    put_marker(ax, lons[0],lats[0],'D',txts[0],'r',label='Cités')
    for i in range(1,len(lons)):
        put_marker(ax, lons[i],lats[i],'D',txts[i],'r')



    #placement hubs
    lons=[-50,-4,1.75,19,110,124,141,107]
    lats=[8,49.5,40,38,12,30,50,0]
    txts=['3','1','2','6','5','5','6','4']

    put_marker(ax, lons[0],lats[0],'o',txts[0],'g',label='Hubs')
    for i in range(1,len(lons)):
        put_marker(ax, lons[i],lats[i],'o',txts[i],'g')


    xlim = ax.get_xlim()

    #placement parallèles
    ax.plot(xlim,[0,0],'k:',linewidth=1,label='Equateur')
    ax.plot(xlim,[66.5,66.5],'r:',linewidth=1,label='Cercle Polaire Nord')
    ax.plot(xlim,[-66.5,-66.5],'r:',linewidth=1,label='Cercle Polaire Sud')


    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.grid(True, alpha=1)

    ax.set_title("Machines, Cités et Hubs")
    ax.legend(loc=(0.9,0.9), framealpha=0.5, fontsize='xx-small')

    ax.axis([-180,180,-87,87])

    save_map(fig, 'rotated_map_Machines_Cities_Hubs_Dent_polygons.png')

    plt.show()

    