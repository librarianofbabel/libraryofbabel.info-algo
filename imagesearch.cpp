#include <Magick++.h>
#include <stdio.h>
#include <boost/multiprecision/gmp.hpp>
#include <iostream>
#include <pthread.h>
#include <cgicc/Cgicc.h>
#include <string>
#include <regex>

using namespace std;
using namespace Magick;

static pthread_mutex_t imagemutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t intmutex = PTHREAD_MUTEX_INITIALIZER;
Image sought;

#define NUM_THREADS 8

struct thread_data {
  int xcoor;
  int ycoor;
  boost::multiprecision::mpz_int exponent;
};

boost::multiprecision::mpz_int restore = 0;
boost::multiprecision::mpz_int *pointer = &restore;

void *quartimg(void *threadarg)
{
  struct thread_data *my_data = (struct thread_data *)threadarg;

  pthread_mutex_lock(&imagemutex);
  Pixels pixcache(sought);
  pthread_mutex_unlock(&imagemutex);

  PixelPacket *pixpax = pixcache.get(my_data->xcoor, my_data->ycoor, 160, 208);
  unsigned int blue, green, red;
  boost::multiprecision::mpz_int total = 0;

  for (unsigned x = 0; x < 33280; ++x) {
    blue = (pixpax->blue + 2184) / 4369;
    green = (pixpax->green + 2184) / 4369;
    red = (pixpax->red + 2184) / 4369;
    total += (blue + (16 * green) + (256 * red)) * my_data->exponent;
    my_data->exponent = my_data->exponent << 12;
    pixpax++;
  }

  pthread_mutex_lock(&intmutex);
  *pointer += total;
  pthread_mutex_unlock(&intmutex);
  pthread_exit(NULL);
}

boost::multiprecision::mpz_int load_mpzint_from_file(const char *fname)
{
  FILE *fp = fopen(fname, "r");
  assert(fp != nullptr);
  std::string digits;
  int c;
  while ((c = getc(fp)) != EOF) {
    if (c == '#') {
      while ((c = getc(fp)) != EOF && c != '\n') {
        // read and discard until end of line
      }
      if (c == EOF) break;
    } else if ('0' <= c && c <= '9') {
      digits.push_back(c);
    }
  }
  fclose(fp);
  return boost::multiprecision::mpz_int(digits);
}

int main()
{
  const boost::multiprecision::mpz_int ainverse = load_mpzint_from_file("ainverse.txt");
  const boost::multiprecision::mpz_int m = load_mpzint_from_file("m.txt");
  const boost::multiprecision::mpz_int c = load_mpzint_from_file("c.txt");
  const boost::multiprecision::mpz_int maskone = load_mpzint_from_file("maskone.txt");
  const boost::multiprecision::mpz_int masktwo = load_mpzint_from_file("masktwo.txt");

  cgicc::Cgicc cgi;
  std::string filename;
  std::string http;
  char flip;
  char canvfill;
  std::string color;
  std::regex sanit("[^A-Za-z0-9._-]");
  std::regex truclr("^[0-9A-F]{3}$");
  std::string frame = "";
  std::string receipt = "";
  unsigned int size;

  cgicc::form_iterator canvas = cgi.getElement("fill");
  if (canvas != cgi.getElements().end()) {
    canvfill = cgi("fill")[0];
  }
  //else {canvfill = "bar";}

  cgicc::form_iterator framenum = cgi.getElement("frame");
  if (framenum != cgi.getElements().end()) {
    frame = cgi("frame")[0];
  }
  //else {frame = 1;}

  cgicc::form_iterator orient = cgi.getElement("flip");
  if (orient != cgi.getElements().end()) {
    flip = cgi("flip")[0];
  }
  //else {flip = "nopref";}
  cgicc::form_iterator coltext = cgi.getElement("colortext");
  if (coltext != cgi.getElements().end() && std::regex_match(cgi("colortext"),truclr)) {
    color = "#" + cgi("colortext");
  } else {
    cgicc::form_iterator colo = cgi.getElement("color");
    if (colo != cgi.getElements().end()) {
      color = cgi("color");
    }
  }  
  cgicc::const_file_iterator file = cgi.getFile("title");
  if (file != cgi.getFiles().end()) {
    receipt = file->getData();
    filename = file->getFilename();
  } else {
    cgicc::form_iterator unires = cgi.getElement("URL");
    if (unires != cgi.getElements().end()) {
      http = cgi("URL");
      filename = http.substr((http.find_last_of("/")+1));
      if (!frame.empty()) {
        http += "[" + frame + "]";
      }
    } else {
      cout << "Location: https://babelia.libraryofbabel.info/imagesearch.html\n\n";
    }
  }

  filename = regex_replace(filename, sanit, "");

  if (!receipt.empty()) { 
    Magick::Blob seekblob(static_cast<const void *>(receipt.c_str()), receipt.size());
    std::list<Image> imagelist;
    readImages(&imagelist, seekblob);
    if (frame.empty()) {
      sought = imagelist.front();
    } else {
      size = imagelist.size();
      unsigned long frint = stoi(frame, nullptr);
      if (frint >= imagelist.size()) {
        sought = imagelist.back();
        frame = to_string(imagelist.size());
      } else {
        std::list<Image>::iterator it = imagelist.begin();
        std::advance(it, frint-1);
        sought = *it;
      }
    }
  } else {
    Image temp(http);
    sought = temp;
  }

  std::size_t width = sought.columns();
  std::size_t height = sought.rows();

  if (canvfill == 's') {
    if (flip == 'p') {
      sought.rotate(270);
      sought.resize("640x416\!");
    } else if (flip == 'l') {
      sought.resize("640x416\!");
    } else {
      if (width >= height) {
        sought.resize("640x416\!");
      } else {
        sought.rotate(270);
        sought.resize("640x416\!");
        flip = 'p';
      }
    }
  } else {
    if (flip == 'p') { //portrait mode
      sought.rotate(270);
      std::size_t temp = height; 
      height = width; 
      width = temp;
    } else if (flip == 'a') {
      if (height > 416 && height > width) {
        sought.rotate(270);
        flip = 'p';
        std::size_t temp = height;
        height = width;
        width = temp;
      }
    }
    if (width > 640 || height > 416) {
      // at least 1 dim. too big
      double sizeup = static_cast<double>(height) / 416;
      double sizeout = static_cast<double>(width) / 640;
      if (sizeup > sizeout) {
        // height proportionally larger
        sizeup = 1 / sizeup;
        sought.scale(Geometry(width * sizeup, height * sizeup));
      } else {
        sizeout = 1 / sizeout;
        sought.scale(Geometry(width * sizeout, height * sizeout));
      }
    }
    if (color.compare("random") == 0) {
      Image rand_img("640x416", "gray50");
      rand_img.fx("rand()");
      rand_img.composite(sought, (640 - sought.columns()) / 2, (416 - sought.rows()) / 2);
      sought = rand_img;
    } else {
      sought.extent(Geometry(640,416), Color(color), CenterGravity);
    }
  }

  pthread_t threads[NUM_THREADS];
  struct thread_data td[NUM_THREADS];
  int i;
  int rc;
  boost::multiprecision::mpz_int expo = 1;

  for (i=0; i < NUM_THREADS; ++i) {
    td[i].xcoor = 160 * (i % 4);
    td[i].ycoor = 208 * (i / 4);
    td[i].exponent = expo;
    expo <<= 399361;
    rc = pthread_create(&threads[i], NULL, quartimg, (void *)&td[i]);
  }

  for (i=0; i < NUM_THREADS; ++i) {
    void *status;
    pthread_join(threads[i], &status);
  }

  boost::multiprecision::mpz_int reverser;
  boost::multiprecision::mpz_int *revp = &reverser;

  *pointer ^= (*pointer >> 1797118);
  *revp = *pointer ^ ((*pointer % masktwo) << 1497599);
  *pointer ^= ((*revp % masktwo) << 1497599);
  *revp = *pointer ^ ((*pointer % maskone) << 698879);
  *revp = *pointer ^ ((*revp % maskone) << 698879);
  *revp = *pointer ^ ((*revp % maskone) << 698879);
  *revp = *pointer ^ ((*revp % maskone) << 698879);
  *pointer ^= ((*revp % maskone) << 698879);
  *revp = *pointer ^ (*pointer >> 1098239);
  *revp = *pointer ^ (*revp >> 1098239);
  *pointer ^= (*revp >> 1098239);

  *pointer = (ainverse * (*pointer - c)) % m;
  if (*pointer < 0) {
    *pointer += m;
  }

  cout << "Content-type: text/html\n\n";
  cout << "<!DOCTYPE HTML><HTML><HEAD>\n";
  cout << "<TITLE>Image Search: " << filename << "</TITLE>";
  cout << "<META CHARSET = \"UTF-8\">\n";
  cout << "<meta name=\"description\" content=\"Results of a search for " << filename << " in the Babel Image Archives.\">\n";
  cout << "<link href=\"https://fonts.googleapis.com/css?family=Vollkorn:400italic,400,700\" rel=\"stylesheet\" type=\"text/css\">";
  cout <<  "<LINK REL=\"stylesheet\" TYPE=\"text/css\" HREF=\"/babelia.css\">\n";
  cout << " <LINK REL=\"icon\" TYPE=\"image/x-icon\" HREF=\"/favicon.png\">\n";
  cout << "<script src=\"https://ajax.googleapis.com/ajax/libs/jquery/2.1.3/jquery.min.js\"></script>\n";
  cout << "<script src=\"/js/imagesearch.js\" type=\"text/javascript\"></script>\n";
  cout <<"</HEAD>";

  cout << "<BODY class = \"srchres\">";

  cout << "<div id = \"bord\" class = \"" << (flip == 'p' ? "portrait" : "searchresult") << "\">";
  cout << "<img class = \"photo\" src = \""; << (flip == 'p' ? "/img/monolith.jpg" : "/img/white.jpg") << "\" id = \"found\">";
  cout << "<div id = \"navigator\">";
  cout << "<img src = \"/img/zoominw.png\" onclick = \"zoomin()\" style = \"cursor:pointer\" title = \"Zoom In\">";
  cout << "<img src = \"/img/zoomoutw.png\" style = \"cursor:pointer\" title = \"Zoom Out\" onclick = \"zoomout()\">";
  cout << "<img src = \"/img/undo3.png\" id = \"rot\" onclick = \"flipper()\" style = \"cursor:pointer\" title = \"Rotate\">";
  cout << "<img src = \"/img/backw4.png\" style = \"cursor:pointer\" title = \"Previous\" onclick = \"image(false)\" id = \"back\">";
  cout << "<img src = \"/img/playbut.png\" onclick = \"postss()\" style = \"cursor:pointer\" title = \"Start Slideshow\" id = \"pauseplay\">";
  cout << "<img src = \"/img/fwd.png\" style = \"cursor:pointer\" title = \"Next\" onclick = \"image(true)\">";
  cout << "<img src = \"/img/bookmark2.png\" style = \"cursor:pointer\" title = \"Bookmarkable\" onclick = \"postbm()\">";
  cout << "<img src = \"/img/download2.png\" style = \"cursor:pointer\" title = \"Download\" onclick = \"postdl()\">";
  cout << "<a href = \"https://babelia.libraryofbabel.info\"><img src = \"/img/homew.png\" title = \"Home\"></a>";
  cout << "</div>\n";
  cout << "<div class = \"locator\">";
  cout << "<SPAN id = \"loc\" style = \"cursor:pointer\" title = \"Click for Full Image Location\" onclick = \"whereis()\">loading</SPAN>";
  if (size > 1) {
    cout << "<br><SPAN id = \"frame\">(" << filename << " frame " << frame << " of " << size <<")</SPAN>";
  }
  cout << "</div>";
  cout << "<input type = \"hidden\" id = \"location\" value = \"" << *pointer << "\">";
  cout << "</div>\n";

  cout << "<FORM ACTION = \"/imagedl.cgi\" METHOD = \"POST\" id = \"post\">";
  cout << "<input type = \"hidden\" id = \"data\" style = \"display:none\" name = \"location\" value = \"\">";
  cout << "<input type = \"hidden\" id = \"tile\" style = \"display:none\" name = \"title\" value = \"\">";
  cout << "<input type = \"hidden\" id = \"orientate\" style = \"display:none\" name = \"flip\" value = \"" << (flip == 'p' ? "portrait" : "landscape") << "\">";
  cout << "</FORM>";
}
